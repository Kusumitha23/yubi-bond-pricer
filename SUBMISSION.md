# Problem 1 — High-Precision Bond Pricing Engine
Candidate Name: Mannem Akshay  
Institution & Roll Identifier: [college name] | [roll number]  
GitHub Repository Link: [repository URL]  
Target Commit Hash: 4605786dadeb9969c5fc674d63deb3c9d97cf791 (expanded in Git archives; use git rev-parse HEAD in a checkout)

## 1. Problem definition
Value a fixed-rate bullet bond at settlement from its contractual terms and a quoted market yield. Explain every remaining payment and quantify observed demand sensitivity when two comparable observations exist.

## 2. Solution approach and use case
A dealer supplies issue and maturity dates, coupon terms, a payment calendar, settlement and yield. The engine builds periods backward from maturity, adjusts payment dates, prices eligible flows and reports accrued interest. The dealer can change yield and reuse the schedule. A separate midpoint elasticity calculation measures relative quantity change divided by relative price change. Two observations describe a historical response and cannot establish causality.

## 3. User interface
A streaming JSONL CLI accepts one quote per line and returns a matching line number with values and supporting flows. Invalid inputs produce attributable errors. A nonzero final status lets a batch operator detect partial failure.

## 4. Architecture and technical approach
Coupon interest equals face × annual coupon × contractual year fraction. Principal is paid once at maturity's adjusted payment date. Discount each payment by (1 + yield/frequency) raised to minus frequency × actual days to payment / 365. Compute one daily discount factor and raise it to integer day offsets. A private 42-digit decimal context isolates caller precision. A bounded cache holds immutable schedule tuples. Coupon accrual basis and the discount clock are independent contractual choices.

## 5. Invariants, concurrency and edge conditions
Settlement-day payments are excluded. Clean plus accrued equals dirty within working precision. Positive future cash flows decrease in value as yield rises. Concurrent readers share immutable schedules. Tests cover par and zero-coupon valuations, leap days, negative yields, delayed payments, first stubs, invalid yields, demand symmetry and parallel replay.

## 6. Empirical benchmarks
CPython 3.13.2, Windows 11 AMD64, one process and one pricing thread. A five-year semiannual bond has ten remaining flows and cycles through 500 yields. At 1,000 warm-cache quotes the engine processed 6,207 quotes/s. At 10,000 it processed 6,180 quotes/s, median 143.4 microseconds and p95 241.8 microseconds. The earlier implementation evaluated a fractional power per flow and processed 800 quotes/s over 10,000 quotes. These single-run figures exclude JSON and cold schedule creation.

## 7. Trade-offs and scalability
The revised algorithm trades tiny intermediate rounding differences for fewer fractional powers. Closed-form tests require 25 or more decimal places of agreement. Each quote still scans every period. At ten times the workload on one repeated term sheet, elapsed time rose from 0.161 to 1.618 seconds. A portfolio with more than 512 active calendars and term combinations can evict schedules. Partition by term sheet across processes and measure cold-cache throughput before sizing a deployment.

## 8. AI assistance audit log
OpenAI Codex (GPT-6) generated and tested the implementation. Its first schedule cache accepted a Boolean frequency after a valid annual quote had warmed the cache. Python treats True and 1 as equal, so the cache bypassed validation on a hit. Enabling typed cache keys separated those calls. A regression test repeats the original two-quote sequence.
