"""
Setup script for X.com scraper package.
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="x-scraper",
    version="1.0.0",
    author="Your Name",
    description="Professional X.com scraper using existing Chrome browser",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/x-scraper",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
    install_requires=[
        "playwright>=1.40.0",
    ],
    entry_points={
        "console_scripts": [
            "x-scraper=main:main",
        ],
    },
)