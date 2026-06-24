from setuptools import setup

setup(
    name="tradingview-api-python",
    version="1.0.0",
    author="Mathieu Colmon",
    description="Python port of TradingView real-time stock/crypto WebSocket API and Indicators scraper.",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/0xAllan123/TradingView-API-Python",
    packages=[
        "tradingviewApiPython",
        "tradingviewApiPython.quote",
        "tradingviewApiPython.chart",
        "tradingviewApiPython.classes"
    ],
    package_dir={
        "tradingviewApiPython": ".",
        "tradingviewApiPython.quote": "quote",
        "tradingviewApiPython.chart": "chart",
        "tradingviewApiPython.classes": "classes"
    },
    install_requires=[
        "websocket-client>=1.8.0",
        "requests>=2.32.0",
    ],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
)
