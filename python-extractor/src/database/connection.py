"""Database connection management for Oracle."""

import oracledb
from contextlib import contextmanager


class DatabaseConnection:
    """Manages Oracle database connections using python-oracledb."""

    def __init__(self, config):
        """
        Initialize database connection manager.

        Args:
            config: Configuration object with connection parameters
        """
        self.config = config
        self.connection_params = config.get_connection_params()

        # Critical: Set this BEFORE any queries to avoid CLOB read() timeouts
        oracledb.defaults.fetch_lobs = False

    @contextmanager
    def get_connection(self):
        """
        Create a database connection context manager.

        Yields:
            Oracle database connection

        Example:
            with db.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT * FROM dual")
        """
        connection = None
        try:
            # Use Thin Mode (default) - no Oracle Client libraries needed
            connection = oracledb.connect(
                user=self.connection_params['user'],
                password=self.connection_params['password'],
                host=self.connection_params['host'],
                port=self.connection_params['port'],
                service_name=self.connection_params['service_name']
            )
            yield connection
        except oracledb.DatabaseError as e:
            raise ConnectionError(f"Failed to connect to Oracle database: {e}")
        finally:
            if connection:
                connection.close()

    def test_connection(self):
        """
        Test the database connection.

        Returns:
            True if connection successful

        Raises:
            ConnectionError if connection fails
        """
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1 FROM DUAL")
                result = cursor.fetchone()
                return result[0] == 1

    def configure_metadata_session(self, cursor):
        """
        Configure DBMS_METADATA transformation parameters for the session.

        Args:
            cursor: Database cursor

        This should be called once per connection before extracting DDL.
        """
        cursor.execute("""
            BEGIN
                -- Add SQL terminators
                DBMS_METADATA.SET_TRANSFORM_PARAM(
                    DBMS_METADATA.SESSION_TRANSFORM,
                    'SQLTERMINATOR',
                    TRUE
                );
                -- Pretty print
                DBMS_METADATA.SET_TRANSFORM_PARAM(
                    DBMS_METADATA.SESSION_TRANSFORM,
                    'PRETTY',
                    TRUE
                );
                -- Exclude storage clauses
                DBMS_METADATA.SET_TRANSFORM_PARAM(
                    DBMS_METADATA.SESSION_TRANSFORM,
                    'STORAGE',
                    FALSE
                );
                -- Exclude segment attributes
                DBMS_METADATA.SET_TRANSFORM_PARAM(
                    DBMS_METADATA.SESSION_TRANSFORM,
                    'SEGMENT_ATTRIBUTES',
                    FALSE
                );
            END;
        """)
