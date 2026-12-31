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
