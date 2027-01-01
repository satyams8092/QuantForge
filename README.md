# QuantForge · Exchange prototype

Open index.html in a modern browser. No server or packages required. Step advances the synthetic market once. Run advances it every half second. Reset clears all orders and replays the same seed.

Try a limit buy below the best bid, then cancel it under Your resting orders. Switch to Market to take available liquidity. The entry message describes the initial execution only. Market remainders expire. Limit remainders rest until matched or cancelled.

This is a single fictional instrument with integer paise and whole units. All orders share a book, including your own opposing orders. No account balances, brokerage connections, historical data, or persistent storage.

## Development

The UI uses book.js. The separate native command-line engine uses the same price-time matching rules. Run in PowerShell from this folder with Node 22. The Windows build script defaults to the project-local LLVM-MinGW compiler in .tools. Set CXX to override it.

    node smoke.js
    node test.js
    .\build.ps1
    node test.js .\exchange.exe
    .\exchange.exe --bench

The benchmark alternates one resting bid and one market sell with no output. It measures elapsed-time throughput for that workload only.

## Native replay

Pipe one command per line. B and S take quantity then price in paise (zero for market). C takes an order ID. Accepted submissions receive sequential IDs starting at 1.

    @("S 5 10000","B 3 0","C 1") | .\exchange.exe

F reports taker ID, maker ID, quantity and maker price. A reports order ID, resting quantity and expired quantity. C reports ID and success (1 or 0).


## Order replay

    node replay.js sample.orders
    node replay.test.js

Replay starts with an empty native order book. Blank lines and # comments are ignored. The JSON report contains the trade tape in execution order, matched units counted once per trade, gross turnover in paise, expired market quantity, failed cancellation count and open quantities by order ID. Numeric quantities are decimal strings to preserve integer precision. The sample matches 33 units across four fills and expires 10 units.

This is a batch tool for small scenarios. It buffers the input and up to 64 MiB of engine output. Turnover measures traded value, not profit. The browser and command-line sessions are independent.

## Windows toolchain

The portable compiler comes from https://github.com/mstorsjo/llvm-mingw/releases/tag/20261215 (ucrt-x86_64). The .tools directory and generated executables are excluded from Git. For a fresh checkout, extract the release so .tools/bin/clang++.exe exists, or pass a compatible compiler path to build.ps1 with -Compiler.

## Python daily backtesting

Use Python 3.12 from the project root. No dependencies are required.

    python -m quantforge
    python -m quantforge --refresh
    python -m quantforge --csv data/my_prices.csv --strategy sma --fast 10 --slow 30 --capital 50000 --fee-bps 5 --slip-bps 2
    python -m unittest discover -s tests -v

The first run downloads the compact IBM daily series from Alpha Vantage with its demo key and caches it in data/IBM.csv. Later runs work offline. For other tickers set ALPHAVANTAGE_API_KEY in the environment and use --symbol. The compact endpoint has limited history. For longer periods supply a CSV with Date (YYYY-MM-DD), Open, High, Low, Close and Volume. Use consistent prices throughout. --start and --end are inclusive and warm-up starts inside that range.

Open reports/IBM/all/index.html for equity curves and trade histories. The same directory contains summary.csv and daily portfolio and execution logs by strategy. Repeat runs overwrite matching files. Use --out to keep separate runs.

Strategies receive a tuple of historical closes and an invested flag. Return True to target a full long position or False for cash. Import run from quantforge.engine to pass a custom signal. Built-ins are hold, sma (fast average above slow), and reversion (buy more than 2% below the 10-session mean, exit at or above the mean). Each strategy starts with separate capital.

Orders execute at the following open with adverse slippage and proportional fees on both sides. One basis point is 0.01%. Whole shares only. Zero-volume days skip execution. Positions are marked at the close without forced liquidation. This model assumes full fills on positive-volume days, no dividends, no split adjustments, no interest and no taxes. Python execution is the default. Native matching is optional. Drawdown is reported as a negative percentage from peak equity. Sharpe uses daily sample volatility, zero risk-free rate and 252 sessions per year.

## Native execution from Python

Build the exchange once with the Windows build script above. On Linux or macOS, use a C++20 compiler to produce an executable named exchange in the repository root.

    python -m quantforge --execution cpp
    python -m quantforge --execution cpp --depth 100
    python -m unittest discover -s tests -v

The first command writes reports/IBM/all/cpp-full/index.html and CSVs. The second uses a maximum of 100 shares per opening order and writes reports/IBM/all/cpp-100/. For Python callers, pass execution="cpp" and optionally depth=100 to run(). Missing binaries raise an error. Native tests skip when the binary is absent.

Python computes signals, order sizes, fees and portfolio balances. Each strategy runs its own exchange subprocess. At an eligible next open the bridge submits a synthetic opposing limit order at the slippage-adjusted price, then sends the strategy market order. Prices use exact integer ticks scaled per pair. Both sides clear before the scale changes. The bridge checks order IDs, maker price, fill size and expiry against the native replies.

Daily OHLCV contains no historical depth or queues. The single synthetic level is a liquidity assumption. With no cap, fills match the original model. With a cap, the expired column counts unfilled shares on that order. No remainder rests overnight. If the signal persists, the next eligible open gets a fresh order sized from remaining cash or inventory. Partial exits release average cost proportionally. No intraday path or competing order flow is reconstructed.
