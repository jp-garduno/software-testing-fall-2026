# Follow-up experiment: why did base users time out during the spike?

Same spike shape as `jmeter/spike_test.jmx` (50 base users, 500 more from second 60 to 90), shortened to 100 s in
total. The API was a temporary copy of `app/server.js` that also recorded when each connection was accepted and, from
an `X-Sent: ${__time()}` header added to the plan, how long each request took from being sent to being handled.

| Run | JMeter `httpclient4.time_to_live` | Requests | Failed | Handled more than 4 s after being sent | Max send-to-handled |
| --- | --- | --- | --- | --- | --- |
| A | 60,000 ms (default) | 11,701 | 125 (121 timeouts, 4 cascaded 404) | 135, all the first request of a new connection | 20.8 s |
| B | 600,000 ms | 11,979 | 0 | 0 | 1.5 s |

The only change in run B is that JMeter keeps its connections open longer.

A repeat of run A (145 failures, same pattern: all 138 late requests were the first of a new connection) was used to
look at when those connections were accepted. The 500 burst connections were accepted at once, while the server was
still idle. From then until the burst ended it accepted only about one new connection every 0.7 s, close to the event
loop delay measured during the spike, and most of the waiting ones (113 of 138) were accepted only after the burst
was over.

A shorter first try with the burst at second 20 (before any connection reached 60 s) also had no failures.

Conclusion: while the CPU is saturated the API keeps serving connections that are already open, but new connections
wait in the queue to be accepted. The base users opened their connections at second 0-10, JMeter replaced them after
60 s, and that is exactly when the spike started.
