"""File writer for DDL output."""

import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Tuple


class FileWriter:
    """Writes DDL content to organized file structure."""

    def __init__(self, base_path: str, logger):
        """
        Initialize file writer.

        Args:
            base_path: Base directory for output files
            logger: Logger instance
        """
        self.base_path = Path(base_path)
        self.logger = logger

    def reset_output_directory(self, categories: List[str]):
        """
        Delete existing output directory and recreate structure.

        Args:
            categories: List of category directories to create
        """
        # Remove entire directory if exists
        if self.base_path.exists():
            self.logger.info(f"Removing existing directory: {self.base_path}")
            shutil.rmtree(self.base_path)

        # Create base directory
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.logger.info(f"Created output directory: {self.base_path}")

        # Create category subdirectories
        for category in categories:
            category_path = self.base_path / category
            category_path.mkdir(exist_ok=True)
            self.logger.debug(f"Created category directory: {category_path}")

    def write_ddl_file(
        self,
        category: str,
        object_name: str,
        ddl_content: str,
        object_type: str = None
    ) -> Path:
        """
        Write DDL content to a file.

        Args:
            category: Category directory (tables, views, etc.)
            object_name: Name of the database object
            ddl_content: DDL content to write
            object_type: Optional object type for header

        Returns:
            Path to the written file
        """
        # Construct filename: {OBJECT_NAME}.sql
        filename = f"{object_name.upper()}.sql"
        filepath = self.base_path / category / filename

        # Prepare content with header
        timestamp = datetime.now().isoformat()
        header = f"""-- Object: {object_name}
-- Type: {object_type or category.upper()[:-1]}
-- Generated: {timestamp}

"""

        # Write file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(header)
            f.write(ddl_content)

            # Ensure trailing newline
            if not ddl_content.endswith('\n'):
                f.write('\n')

        self.logger.debug(f"Wrote {filepath}")
        return filepath

    def write_category(
        self,
        category: str,
        objects: List[Tuple[str, str]],
        object_type: str = None
    ) -> int:
        """
        Write all objects in a category.

        Args:
            category: Category directory
            objects: List of (object_name, ddl) tuples
            object_type: Optional object type for headers

        Returns:
            Number of files written
        """
        written = 0

        for object_name, ddl in objects:
            try:
                self.write_ddl_file(category, object_name, ddl, object_type)
                written += 1
            except Exception as e:
                self.logger.error(
                    f"Failed to write {category}/{object_name}.sql: {e}"
                )

        self.logger.info(f"Wrote {written} files to {category}/")
        return written

    def write_summary(self, results: dict, stats: dict):
        """
        Write a summary file with extraction statistics.

        Args:
            results: Dictionary of extraction results
            stats: Dictionary of statistics
        """
        summary_file = self.base_path / 'EXTRACTION_SUMMARY.txt'

        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("Oracle Schema Extraction Summary\n")
            f.write("=" * 50 + "\n\n")

            f.write(f"Schema: {stats.get('schema', 'N/A')}\n")
            f.write(f"Extraction Time: {stats.get('timestamp', 'N/A')}\n")
            f.write(f"Duration: {stats.get('duration', 'N/A'):.2f} seconds\n\n")

            f.write("Objects Extracted:\n")
            f.write("-" * 50 + "\n")

            total = 0
            for category, objects in results.items():
                count = len(objects)
                total += count
                f.write(f"  {category.capitalize():<20} {count:>5}\n")

            f.write("-" * 50 + "\n")
            f.write(f"  {'Total':<20} {total:>5}\n\n")

            f.write(f"Success Rate: {stats.get('success', 0)}/{stats.get('total', 0)}\n")
            if stats.get('failed', 0) > 0:
                f.write(f"Failed: {stats['failed']}\n")

        self.logger.info(f"Wrote summary to {summary_file}")

    def get_stats(self) -> dict:
        """
        Get statistics about written files.

        Returns:
            Dictionary with file counts by category
        """
        stats = {}

        if not self.base_path.exists():
            return stats

        for category_path in self.base_path.iterdir():
            if category_path.is_dir():
                count = len(list(category_path.glob('*.sql')))
                stats[category_path.name] = count

        return stats
