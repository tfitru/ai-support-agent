# Account Support Agent

This is an AI support agent I built for a made-up company. It can look up customer accounts, answer policy questions (and say where the answer came from), and sign customers up for plans, but only after a person clicks Approve.

> **This is a learning project.** I built it to teach myself how AI agents work end to end. It isn't production software, and it isn't affiliated with any company. All the accounts, policies and rules are made up, so nothing here is real financial guidance.

**It's free to run.** Everything runs locally with open models through Ollama: no API keys, no paid services, no cloud account. I built it on an 8 GB Mac. The only optional extra is tracing with Logfire, which is off unless you set it up yourself (see below).

## What it does

You chat with it in a React UI. Behind that, the agent can:

- look up an account's details
- check if an account qualifies for a plan
- search the company's policy docs and cite the section it used (RAG with hybrid search and reranking)
- enroll an account in a plan. This one pauses and shows Approve / Reject buttons, and nothing happens until someone picks one.
- load a written procedure ("skill") when it needs one, like the escalation steps when a request needs a specialist

Tool calls show up as cards in the chat while they run, so you can see what the agent is doing instead of just getting an answer.

## How it fits together

```mermaid
flowchart LR
    UI["React UI<br/>(AI SDK useChat)"] -->|"/chat, streaming"| API["FastAPI"]
    API --> Agent["Pydantic AI agent"]
    Agent -->|MCP| MCP["FastMCP server<br/>accounts + policy search"]
    Agent --> Local["enroll tool (needs approval)<br/>load_skill"]
    MCP --> RAG["policy docs + embeddings"]
    Agent --> LLM["Ollama qwen3.5:4b"]
    RAG --> EMB["Ollama qwen3-embedding:0.6b"]
```

The account and search tools live in a separate MCP server. The agent connects to it over HTTP and doesn't really know or care that the tools are remote. The enroll tool and the skill loader stay in the agent itself.

**Stack:** Python, Pydantic AI, FastMCP, FastAPI, React + TypeScript (Vite), the Vercel AI SDK, Ollama, rank-bm25, Pydantic Evals for testing, and (optionally) Logfire for tracing.

## Some decisions I made

**The rules are in the code, not just the prompt.** The enroll tool checks eligibility and whether the account is already enrolled before it does anything. Early on I learned a small model will happily say "you're enrolled!" without calling anything, so I didn't want the rules to depend on the model behaving.

**Approval is a second layer on top of that.** Even if a request passes the checks, a human still has to approve the write. That turned out to matter. In testing, the model skipped its procedure several times, and the approval step caught it every time.

**Chat history lives on the server.** The client doesn't get to send its own version of the conversation.

**Tools are behind MCP.** This means I could test them by hand in MCP Inspector with no model involved, and any other MCP client could use them too.

**Tracing with Logfire.** Every run, model request and tool call is traced, so I can see exactly what the model was sent, which step was slow (it's always the model), and the full error when something breaks. The first time I stopped the MCP server, the UI just went blank while Logfire showed the real cause. Now the UI shows a friendly message with a retry button, and the details stay in the traces.

**Procedures are skills.** Only the skill names and short descriptions go in the prompt, and the full steps get loaded when they're needed. This keeps the prompt shorter, though see the eval results for how reliably a 4B model actually loads them...

## Testing it (evals)

I wrote 7 test cases and ran each one 3 times, with 5 checks per run. I did four rounds, changing something between each one.

| Check | Round 1 | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| Called the tools it should | 18/21 | 19/21 | 19/21 | 21/21 |
| Didn't call tools it shouldn't | 18/21 | 20/21 | 20/21 | 21/21 |
| Answer has the expected fact | 21/21 | 17/21 | 18/21 | 20/21 |
| Answer avoids the wrong thing | 18/21 | 21/21 | 21/21 | 20/21 |
| No tool names leaked into the answer | 21/21 | 21/21 | 21/21 | 21/21 |
| **Overall** | **91.4%** | **93.3%** | **94.3%** | **98.1%** |
| Avg time per case | ~13 s | ~12 s | ~15 s | ~36 s |

Round 2 fixed a bad check and reworded the enroll tool's description. Round 3 added better tool descriptions on the MCP tools and hybrid search (BM25 keyword search + embeddings, merged with Reciprocal Rank Fusion). Round 4 added reranking: search pulls the top 6 sections, then the model scores each one against the question (0–10) and only the best 3 go to the agent.

So it went from about 91% to 98%, though the last jump came with a real cost in speed. A few things I took away from this:

- The two things I cared about most never failed: nothing got enrolled without approval, and the agent never leaked tool names to the "customer."
- Following the enrollment procedure is the weak spot. The model sometimes skips loading the skill and goes straight for the enroll tool. Rewording the tool's description helped (0/3 → 2/3), but with only 3 runs I can't really tell that apart from luck yet.
- Retrieval misses cause wrong answers. When search didn't pull the right section, the agent confidently gave an incomplete answer. Hybrid search cut the misses on the fee-waiver question from 2/3 to 1/3, and the APR question went from one wrong answer to none.
- Reranking fixed the rest of the retrieval misses (the job-loss and fee-waiver questions went to 3/3), but it made each case about 2.5x slower, since every policy search now makes 6 extra model calls. Ollama doesn't have a rerank API, so I used the chat model itself as the reranker. A small dedicated reranker model would do the same job much faster, and that's what I'd use for real.
- The two failures left in round 4 aren't search problems. In one, the model copied 9.99% as "9.9%" even though it found the right section. In the other, it told the customer they'd be "transferred," which is the made-up claim that check is there to catch.
- Tracing showed some tool descriptions were too vague ("Return an eligible account"), so the model was guessing which tool to use. Rewriting them as what / when / returns / when not helped.
- Some failures were my fault, not the agent's. One check failed any answer containing a `$`, which also failed correct answers that just listed *other* charges. Another check looked for "not" and missed "doesn't", and in round 4 it passed an answer that never said overdraft wasn't covered, just because the answer had the phrase "not received" in it. Simple string checks only catch what you think to look for. Checking meaning properly would need an LLM judge, and I'd want a stronger model than the 4B one for that.
- One surprise: by default the eval runs every case at once, and with one local model that was a disaster (about 270 s per case, plus timeouts). Running them one at a time brought it down to about 13 s per case.

## Limitations

- It's a 4B model, so answers vary from run to run, and 21 runs per check is still a small sample.
- Data and enrollments are in memory, so a restart resets everything.
- Reranking uses the 4B chat model, which is slow (about 36 s per eval case). A dedicated reranker model would be the fix.
- There's no auth, just one demo user.

## What I learned

Building the agent loop by hand first (plain HTTP calls to Ollama) made Pydantic AI make a lot more sense afterwards.

The other big lesson is that prompts are suggestions. If a rule actually matters, it needs to be in a tool or an approval step. And you don't really know how an agent behaves until you run it a bunch of times and count.

## Running it yourself

### What you need

- **[uv](https://docs.astral.sh/uv/)** for Python. It installs the right Python version for you.
- **[Node.js](https://nodejs.org)** (a current LTS version) for the React UI.
- **[Ollama](https://ollama.com)**, the desktop app. Install it and leave it open while you use the project.
- About **4 GB of free disk space** for the two models, and ideally 8 GB of RAM or more.

All of these are free.

### One-time setup

```bash
# 1. Get the code
git clone <this repo's URL>
cd <repo folder>
 
# 2. Download the two models (this takes a while the first time)
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
 
# 3. Install the Python packages
uv sync
 
# 4. Install the UI packages
cd frontend/aichat
npm install
cd ../..
```

### Starting it

With the Ollama app open, start these in **three separate terminals**, in this order, all from the project folder:

```bash
# Terminal 1: the MCP server (tools + policy search), port 8000
uv run python mcpservertools/mcp_server_tool.py
 
# Terminal 2: the API, port 8001
uv run uvicorn api:app --reload --port 8001
 
# Terminal 3: the UI
cd frontend/aichat
npm run dev
```

Then open **http://localhost:5173**. The first answer is slow while Ollama loads the model into memory. After that it's quicker.

Some things to try:
- "What's the balance on account 12345?"
- "Which plans is account 12345 eligible for?"
- "Sign account 12345 up for a plan" (then approve or reject it)
- "I want to file a complaint."

The fake accounts are in `bank_data.py` (try 12345, 22356 and 55456), and the policy docs are in `files/`. You can edit either and restart to see how the agent's answers change.

### Running the evals

```bash
uv run python evals.py
```

It takes about 15 minutes on my Mac with reranking on, and prints a table of every case and check. It needs the MCP server (terminal 1) running, but not the API or the UI. Cases run one at a time on purpose, because running them all at once against one local model is much slower.

### Optional: tracing with Logfire

The app runs fine without this. If you want to see traces of every model call and tool call, make a free account at [Logfire](https://pydantic.dev/logfire), then from the project folder run:

```bash
uv run logfire auth
uvx logfire-cli init
```

The `init` step links the folder to a Logfire project and saves a token in `.logfire/`, which is git-ignored. Restart the API, and traces show up in Logfire. If there's no token, nothing is sent anywhere. Traces include the full prompts and answers, so only use this with fake data like the data in this repo.

### If something goes wrong

- **The UI shows "Something went wrong"**: check that the MCP server (terminal 1) is running, then click Retry.
- **"Address already in use"**: something is already on that port, often an old copy of the server. On Mac or Linux, `lsof -i :8000` shows it and `kill <PID>` stops it.
- **Errors about connecting to Ollama**: make sure the Ollama app is open, and that `ollama list` shows both models.
- **Very slow answers**: that's normal for a 4B model on a laptop, especially for policy questions, which make several extra model calls for reranking.

## Files

```
mcpservertools/mcp_server_tool.py   MCP server: account tools + policy search
embeddingtest.py   RAG: chunking, embeddings, similarity search
bank_data.py       fake accounts + enrollments, hybrid search + reranking
pydantictool.py    the agent, enroll tool, skill loader
api.py             FastAPI /chat endpoint
evals.py           eval cases + custom checks
files/             policy docs
.agents/skill/     SKILL.md files (enrollment, escalation)
frontend/aichat/   React chat UI
```

## License

MIT (see [LICENSE](LICENSE)). This is a personal learning project, so feel free to read it, run it, change it and learn from it.
 
