"""Configuration loader for the Oracle schema extractor."""

import json
import os
from pathlib import Path
from dotenv import load_dotenv


class Config:
    """Configuration manager for database connection and extraction settings."""

    def __init__(self, config_path='config.json'):
        """
        Load configuration from JSON file and environment variables.

        Args:
            config_path: Path to the configuration JSON file
        """
        # Load environment variables from .env file
        load_dotenv()

        # Load JSON configuration
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_file, 'r') as f:
            self._config = json.load(f)

        # Override with environment variables if provided
        self.user = os.getenv('ORACLE_USER')
        self.password = os.getenv('ORACLE_PASSWORD')

        if not self.user or not self.password:
            raise ValueError(
                "Oracle credentials not found. Please set ORACLE_USER and ORACLE_PASSWORD "
                "in .env file or environment variables."
            )

    @property
    def host(self):
        """Oracle database host."""
        return self._config['oracle']['host']

    @property
    def port(self):
        """Oracle database port."""
        return self._config['oracle']['port']

    @property
    def service_name(self):
        """Oracle database service name."""
        return self._config['oracle']['service_name']

    @property
    def schema(self):
        """Schema to extract."""
        return self._config['oracle']['schema']

    @property
    def output_base_path(self):
        """Base path for output files."""
        return self._config['output']['base_path']

    @property
    def categories(self):
        """List of object categories to extract."""
        return self._config['output']['categories']

    @property
    def include_indexes(self):
        """Whether to include indexes."""
        return self._config['extraction'].get('include_indexes', True)

    @property
    def include_triggers(self):
        """Whether to include triggers."""
        return self._config['extraction'].get('include_triggers', True)

    @property
    def max_retries(self):
        """Maximum number of retries for failed operations."""
        return self._config['extraction'].get('max_retries', 3)

    @property
    def timeout_seconds(self):
        """Timeout for database operations in seconds."""
        return self._config['extraction'].get('timeout_seconds', 30)

    def get_connection_params(self):
        """
        Get database connection parameters.

        Returns:
            Dictionary with connection parameters
        """
        return {
            'user': self.user,
            'password': self.password,
            'host': self.host,
            'port': self.port,
            'service_name': self.service_name
        }

    def to_dict(self):
        """Convert configuration to dictionary (excluding sensitive data)."""
        return {
            'host': self.host,
            'port': self.port,
            'service_name': self.service_name,
            'schema': self.schema,
            'output_base_path': self.output_base_path,
            'categories': self.categories,
            'include_indexes': self.include_indexes,
            'include_triggers': self.include_triggers,
            'max_retries': self.max_retries,
            'timeout_seconds': self.timeout_seconds
        }
