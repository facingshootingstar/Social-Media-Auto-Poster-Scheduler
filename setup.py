"""
Setup configuration for Social Media Auto Poster & Scheduler.
"""

from setuptools import setup, find_packages

setup(
    name="social-media-auto-poster",
    version="1.0.0",
    description="Automated social media posting and scheduling for LinkedIn, X/Twitter, and Instagram",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="Social Media Auto Poster",
    url="https://github.com/facingshootingstar/Social-Media-Auto-Poster-Scheduler",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "python-dotenv>=1.0.0",
        "rich>=13.0.0",
        "APScheduler>=3.10.0",
        "pandas>=2.2.0",
        "Pillow>=10.0.0",
        "requests>=2.31.0",
        "tweepy>=4.14.0",
        "instagrapi>=2.1.0",
        "gspread>=6.0.0",
        "google-auth>=2.20.0",
        "Flask>=3.0.0",
    ],
    entry_points={
        "console_scripts": [
            "autoposter=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Communications",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "License :: OSI Approved :: MIT License",
    ],
)
