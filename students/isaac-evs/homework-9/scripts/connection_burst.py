"""Open N TCP connections to the server at the same instant and count how many succeed.

This isolates one hypothesis from the spike and stress tests: that a burst of simultaneous NEW connections is what
fails (the kernel's accept queue is small), independently of the request load. Each connection sends one
GET /posts/1 and must receive a 200. Usage (from homework-9/):  python scripts/connection_burst.py [port]
"""

import asyncio
import sys
from collections import Counter

REQUEST = b"GET /posts/1 HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n"


async def one(port, gate):
    await gate.wait()  # every task connects in the same event-loop turn
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), timeout=5)
        writer.write(REQUEST)
        await writer.drain()
        head = await asyncio.wait_for(reader.read(64), timeout=5)
        writer.close()
        return "ok" if b" 200 " in head else "bad response"
    except asyncio.TimeoutError:
        return "timeout"
    except OSError as error:
        return type(error).__name__ + (" (" + error.strerror + ")" if error.strerror else "")


async def burst(port, count):
    gate = asyncio.Event()
    tasks = [asyncio.create_task(one(port, gate)) for _ in range(count)]
    await asyncio.sleep(0.2)
    gate.set()
    return Counter(await asyncio.gather(*tasks))


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    print("simultaneous new connections -> outcome (3 repetitions each, 3 s apart)")
    for count in (50, 100, 128, 150, 200, 300, 500, 1000, 1500):
        results = []
        for _ in range(3):
            results.append(asyncio.run(burst(port, count)))
            import time

            time.sleep(3)
        summary = " | ".join(
            f"{r.get('ok', 0)}/{count} ok" + "".join(f", {v} {k}" for k, v in r.items() if k != "ok") for r in results
        )
        print(f"{count:5d}: {summary}")


if __name__ == "__main__":
    main()
