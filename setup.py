"""
Setup configuration for Saudi Real Estate Analyzer.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / 'README.md'
long_description = readme_file.read_text(encoding='utf-8') if readme_file.exists() else ''

setup(
    name='saudi-real-estate-analyzer',
    version='1.0.0',
    author='Your Name',
    author_email='your.email@example.com',
    description='High-performance real estate price analysis engine for Saudi Arabia',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/yourusername/saudi-real-estate-analyzer',
    packages=find_packages(),
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Topic :: Software Development :: Libraries :: Python Modules',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    python_requires='>=3.9',
    install_requires=[
        'requests>=2.31.0',
        'beautifulsoup4>=4.12.2',
        'lxml>=4.9.3',
        'pandas>=2.1.0',
        'numpy>=1.25.2',
        'redis>=5.0.0',
        'pyyaml>=6.0.1',
        'python-dateutil>=2.8.2',
        'sqlalchemy>=2.0.20',
        'fake-useragent>=1.2.1',
        'tenacity>=8.2.3',
        'colorama>=0.4.6',
        'tabulate>=0.9.0',
    ],
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-cov>=4.1.0',
            'pytest-asyncio>=0.21.1',
            'black>=23.7.0',
            'flake8>=6.1.0',
            'mypy>=1.4.1',
        ],
    },
    entry_points={
        'console_scripts': [
            'saudi-real-estate=main:main',
        ],
    },
    include_package_data=True,
    package_data={
        'config': ['*.yaml'],
    },
)
