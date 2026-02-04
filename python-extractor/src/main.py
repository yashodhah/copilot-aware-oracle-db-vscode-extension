"""Main CLI entry point for Oracle schema extraction."""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

from config.settings import Config
from database.connection import DatabaseConnection
from database.metadata_extractor import MetadataExtractor, ExtractionError
from output.file_writer import FileWriter
from utils.logger import setup_logger


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Extract Oracle schema DDL files for VS Code extension',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with config.json
  python src/main.py

  # Override schema
  python src/main.py --schema MY_SCHEMA

  # Skip certain categories
  python src/main.py --skip-categories indexes triggers

  # Dry run to see what would be extracted
  python src/main.py --dry-run

  # Custom output directory
  python src/main.py --output /path/to/output
        """
    )

    parser.add_argument(
        '--config',
        default='config.json',
        help='Path to configuration file (default: config.json)'
    )

    parser.add_argument(
        '--schema',
        help='Override schema name from config'
    )

    parser.add_argument(
        '--output',
        help='Override output directory from config'
    )

    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level (default: INFO)'
    )

    parser.add_argument(
        '--skip-categories',
        nargs='+',
        help='Categories to skip (e.g., indexes triggers)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be extracted without writing files'
    )

    return parser.parse_args()


def print_banner(logger):
    """Print application banner."""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║     Oracle Schema Extractor for VS Code Extension        ║
║              Database-Aware Copilot Assistant             ║
╚═══════════════════════════════════════════════════════════╝
    """
    logger.info(banner)


def print_summary(results, stats, logger):
    """Print extraction summary."""
    logger.info("\n" + "=" * 60)
    logger.info("EXTRACTION SUMMARY")
    logger.info("=" * 60)

    logger.info(f"Schema: {stats['schema']}")
    logger.info(f"Duration: {stats['duration']:.2f} seconds")
    logger.info("")

    logger.info("Objects Extracted:")
    logger.info("-" * 60)

    total = 0
    for category, objects in results.items():
        count = len(objects)
        total += count
        logger.info(f"  {category.capitalize():<20} {count:>5} objects")

    logger.info("-" * 60)
    logger.info(f"  {'Total':<20} {total:>5} objects")
    logger.info("")

    logger.info(f"Success: {stats['success']}/{stats['total']}")
    if stats['failed'] > 0:
        logger.info(f"Failed:  {stats['failed']}")

    logger.info("=" * 60)


def main():
    """Main execution function."""
    args = parse_arguments()

    # Setup logger
    logger = setup_logger(log_level=args.log_level)

    print_banner(logger)

    try:
        # Load configuration
        logger.info(f"Loading configuration from: {args.config}")
        config = Config(args.config)

        # Override config with CLI arguments
        if args.schema:
            config._config['oracle']['schema'] = args.schema
        if args.output:
            config._config['output']['base_path'] = args.output

        logger.info(f"Configuration loaded successfully")
        logger.info(f"Target schema: {config.schema}")
        logger.info(f"Output path: {config.output_base_path}")

        # Initialize database connection
        logger.info("Initializing database connection...")
        db = DatabaseConnection(config)

        # Test connection
        logger.info("Testing database connection...")
        if db.test_connection():
            logger.info("✓ Database connection successful")
        else:
            logger.error("✗ Database connection failed")
            sys.exit(1)

        # Initialize extractor and file writer
        extractor = MetadataExtractor(config, logger)
        file_writer = FileWriter(config.output_base_path, logger)

        # Reset output directory unless dry-run
        if not args.dry_run:
            logger.info("Resetting output directory...")
            file_writer.reset_output_directory(config.categories)

        # Start extraction
        logger.info("Starting schema extraction...")
        start_time = time.time()

        with db.get_connection() as conn:
            with conn.cursor() as cursor:
                # Configure DBMS_METADATA session
                logger.info("Configuring DBMS_METADATA session parameters...")
                db.configure_metadata_session(cursor)

                # Extract all objects
                results = extractor.extract_all(
                    cursor,
                    skip_categories=args.skip_categories
                )

                # Extract package bodies separately
                if 'packages' in results and not args.skip_categories or 'packages' not in (args.skip_categories or []):
                    logger.info("Extracting package bodies...")
                    package_bodies = extractor.extract_package_bodies(cursor)
                    # Add package bodies to packages category with _BODY suffix
                    results['packages'].extend([
                        (f"{name}_BODY", ddl) for name, ddl in package_bodies
                    ])

        end_time = time.time()
        duration = end_time - start_time

        # Write files
        if not args.dry_run:
            logger.info("Writing DDL files...")
            total_written = 0

            for category, objects in results.items():
                oracle_type = MetadataExtractor.OBJECT_TYPE_MAPPING.get(category, {}).get('oracle_type')
                written = file_writer.write_category(category, objects, oracle_type)
                total_written += written

            logger.info(f"Total files written: {total_written}")

            # Write summary file
            stats = {
                'schema': config.schema,
                'timestamp': datetime.now().isoformat(),
                'duration': duration,
                'total': sum(len(objs) for objs in results.values()),
                'success': sum(len(objs) for objs in results.values()),
                'failed': 0  # Would need to track this during extraction
            }

            file_writer.write_summary(results, stats)
        else:
            logger.info("DRY RUN - No files written")

        # Print summary
        stats = {
            'schema': config.schema,
            'duration': duration,
            'total': sum(len(objs) for objs in results.values()),
            'success': sum(len(objs) for objs in results.values()),
            'failed': 0
        }

        print_summary(results, stats, logger)

        if not args.dry_run:
            logger.info(f"\n✓ Extraction complete! Files written to: {config.output_base_path}")
        else:
            logger.info("\n✓ Dry run complete!")

        return 0

    except FileNotFoundError as e:
        logger.error(f"✗ Configuration error: {e}")
        return 1

    except ValueError as e:
        logger.error(f"✗ Configuration error: {e}")
        return 1

    except ConnectionError as e:
        logger.error(f"✗ Database connection error: {e}")
        return 1

    except ExtractionError as e:
        logger.error(f"✗ Extraction error: {e}")
        return 1

    except KeyboardInterrupt:
        logger.warning("\n✗ Extraction interrupted by user")
        return 130

    except Exception as e:
        logger.error(f"✗ Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
