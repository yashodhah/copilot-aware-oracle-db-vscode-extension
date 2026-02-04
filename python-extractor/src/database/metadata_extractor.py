"""Metadata extraction from Oracle database using DBMS_METADATA."""

import time
import oracledb
from typing import Dict, List, Optional, Tuple


class ExtractionError(Exception):
    """Base exception for extraction errors."""
    pass


class MetadataExtractionError(ExtractionError):
    """Failed to extract DDL for specific object."""

    def __init__(self, object_type, object_name, original_error):
        self.object_type = object_type
        self.object_name = object_name
        self.original_error = original_error
        super().__init__(
            f"Failed to extract {object_type} '{object_name}': {original_error}"
        )


class MetadataExtractor:
    """Extracts Oracle database metadata using DBMS_METADATA package."""

    # Mapping of categories to Oracle object types and discovery queries
    OBJECT_TYPE_MAPPING = {
        'tables': {
            'oracle_type': 'TABLE',
            'query': "SELECT table_name FROM all_tables WHERE owner = :schema ORDER BY table_name"
        },
        'views': {
            'oracle_type': 'VIEW',
            'query': "SELECT view_name FROM all_views WHERE owner = :schema ORDER BY view_name"
        },
        'procedures': {
            'oracle_type': 'PROCEDURE',
            'query': """
                SELECT object_name
                FROM all_procedures
                WHERE owner = :schema
                  AND object_type = 'PROCEDURE'
                  AND procedure_name IS NULL
                ORDER BY object_name
            """
        },
        'functions': {
            'oracle_type': 'FUNCTION',
            'query': """
                SELECT object_name
                FROM all_procedures
                WHERE owner = :schema
                  AND object_type = 'FUNCTION'
                  AND procedure_name IS NULL
                ORDER BY object_name
            """
        },
        'packages': {
            'oracle_type': 'PACKAGE',
            'query': """
                SELECT object_name
                FROM all_objects
                WHERE owner = :schema
                  AND object_type = 'PACKAGE'
                ORDER BY object_name
            """
        },
        'indexes': {
            'oracle_type': 'INDEX',
            'query': """
                SELECT index_name
                FROM all_indexes
                WHERE owner = :schema
                  AND generated = 'N'
                ORDER BY index_name
            """
        },
        'triggers': {
            'oracle_type': 'TRIGGER',
            'query': """
                SELECT trigger_name
                FROM all_triggers
                WHERE owner = :schema
                ORDER BY trigger_name
            """
        }
    }

    def __init__(self, config, logger):
        """
        Initialize metadata extractor.

        Args:
            config: Configuration object
            logger: Logger instance
        """
        self.config = config
        self.logger = logger
        self.schema = config.schema.upper()
        self.max_retries = config.max_retries

    def discover_objects(self, cursor, category: str) -> List[str]:
        """
        Discover database objects of a given category.

        Args:
            cursor: Database cursor
            category: Object category (tables, views, etc.)

        Returns:
            List of object names
        """
        if category not in self.OBJECT_TYPE_MAPPING:
            self.logger.warning(f"Unknown category: {category}")
            return []

        query = self.OBJECT_TYPE_MAPPING[category]['query']

        try:
            cursor.execute(query, schema=self.schema)
            objects = [row[0] for row in cursor.fetchall()]
            self.logger.info(f"Found {len(objects)} {category}")
            return objects
        except oracledb.DatabaseError as e:
            self.logger.error(f"Failed to discover {category}: {e}")
            return []

    def extract_ddl(
        self,
        cursor,
        object_type: str,
        object_name: str
    ) -> Optional[str]:
        """
        Extract DDL for a single object with retry logic.

        Args:
            cursor: Database cursor
            object_type: Oracle object type (TABLE, VIEW, etc.)
            object_name: Name of the object

        Returns:
            DDL string or None if extraction failed

        Raises:
            MetadataExtractionError if extraction fails after retries
        """
        for attempt in range(self.max_retries):
            try:
                # Use DBMS_METADATA.GET_DDL to extract DDL
                cursor.execute(
                    """
                    SELECT DBMS_METADATA.GET_DDL(:obj_type, :obj_name, :schema)
                    FROM DUAL
                    """,
                    obj_type=object_type,
                    obj_name=object_name,
                    schema=self.schema
                )

                result = cursor.fetchone()
                if result and result[0]:
                    ddl = result[0]
                    self.logger.debug(f"Extracted {object_type} {object_name}")
                    return ddl
                else:
                    self.logger.warning(f"No DDL returned for {object_type} {object_name}")
                    return None

            except oracledb.DatabaseError as e:
                error_obj, = e.args

                # ORA-31603: object not found in schema
                if error_obj.code == 31603:
                    self.logger.warning(
                        f"Object {object_name} not found in schema {self.schema}, skipping"
                    )
                    return None

                # Retry on transient errors (ORA-01089, ORA-12170)
                if attempt < self.max_retries - 1 and error_obj.code in [1089, 12170]:
                    wait_time = 2 ** attempt  # Exponential backoff
                    self.logger.warning(
                        f"Transient error {error_obj.code} for {object_name}, "
                        f"retrying in {wait_time}s ({attempt + 1}/{self.max_retries})"
                    )
                    time.sleep(wait_time)
                    continue

                # Fatal error
                self.logger.error(
                    f"Failed to extract {object_type} {object_name}: "
                    f"ORA-{error_obj.code}: {error_obj.message}"
                )
                raise MetadataExtractionError(object_type, object_name, e)

        return None

    def extract_all(
        self,
        cursor,
        categories: Optional[List[str]] = None,
        skip_categories: Optional[List[str]] = None
    ) -> Dict[str, List[Tuple[str, str]]]:
        """
        Extract DDL for all objects in specified categories.

        Args:
            cursor: Database cursor
            categories: List of categories to extract (None = all)
            skip_categories: List of categories to skip

        Returns:
            Dictionary mapping category to list of (object_name, ddl) tuples
        """
        if categories is None:
            categories = list(self.OBJECT_TYPE_MAPPING.keys())

        if skip_categories:
            categories = [c for c in categories if c not in skip_categories]

        # Filter based on config
        if not self.config.include_indexes and 'indexes' in categories:
            categories.remove('indexes')
        if not self.config.include_triggers and 'triggers' in categories:
            categories.remove('triggers')

        results = {}
        total_objects = 0
        successful = 0
        failed = 0

        for category in categories:
            self.logger.info(f"Processing category: {category}")

            # Discover objects
            object_names = self.discover_objects(cursor, category)
            total_objects += len(object_names)

            # Extract DDL for each object
            category_results = []
            oracle_type = self.OBJECT_TYPE_MAPPING[category]['oracle_type']

            for object_name in object_names:
                try:
                    ddl = self.extract_ddl(cursor, oracle_type, object_name)
                    if ddl:
                        category_results.append((object_name, ddl))
                        successful += 1
                    else:
                        failed += 1
                except MetadataExtractionError:
                    failed += 1
                    continue

            results[category] = category_results
            self.logger.info(
                f"Extracted {len(category_results)}/{len(object_names)} {category}"
            )

        self.logger.info(
            f"Extraction complete: {successful}/{total_objects} successful, "
            f"{failed} failed"
        )

        return results

    def extract_package_bodies(self, cursor) -> List[Tuple[str, str]]:
        """
        Extract package bodies separately (they use a different object type).

        Args:
            cursor: Database cursor

        Returns:
            List of (package_name, ddl) tuples
        """
        self.logger.info("Processing package bodies")

        # Discover package bodies
        cursor.execute(
            """
            SELECT object_name
            FROM all_objects
            WHERE owner = :schema
              AND object_type = 'PACKAGE BODY'
            ORDER BY object_name
            """,
            schema=self.schema
        )

        package_names = [row[0] for row in cursor.fetchall()]
        self.logger.info(f"Found {len(package_names)} package bodies")

        results = []
        for package_name in package_names:
            try:
                ddl = self.extract_ddl(cursor, 'PACKAGE_BODY', package_name)
                if ddl:
                    results.append((package_name, ddl))
            except MetadataExtractionError:
                continue

        self.logger.info(f"Extracted {len(results)}/{len(package_names)} package bodies")
        return results
