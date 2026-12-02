# Research LLM eval and safety courses

- Launched: 2026-11-26 16:46 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Research task: find FREE courses, available worldwide, that teach how to evaluate, test, secure and monitor LLM applications, RAG systems and AI agents, which a software tester could use to move into AI QA. Use web search and fetch the actual course pages so you report real structure, not guesses.

Cover at least these sources, plus anything else credible you find (aim for 12-18 offerings):
- DeepLearning.AI free short courses on evaluation, testing, red teaming, LLMOps, quality and safety, RAG evaluation, agent evaluation (list every relevant one you find)
- Hugging Face courses (LLM course, Agents course, any evaluation material)
- Anthropic free courses (for example the public courses on GitHub and Anthropic's education pages, including any on evaluations and prompt engineering)
- Microsoft free courses (Generative AI for Beginners, AI Agents for Beginners, Responsible AI on Microsoft Learn)
- Google free courses (Machine Learning Crash Course, generative AI learning paths)
- Observability and eval tool vendors with free courses (Arize / Phoenix, Weights & Biases, Langfuse, LangChain Academy for LangSmith or LangGraph, Confident AI / DeepEval, promptfoo)
- OWASP Top 10 for LLM Applications learning material, and any free AI red-teaming course

For each offering record:
- name, provider, URL, free status (fully free, free to audit), and whether it is current (last update year if visible)
- target audience and prerequisites
- structure: modules or lessons, with their titles
- topics covered, mapped to this list where possible: ML basics; LLM internals (tokens, sampling); prompt engineering; eval datasets and metrics; LLM-as-judge; statistics for non-deterministic testing; RAG testing; agent and multi-agent testing; security and red teaming; bias and responsible AI; performance and cost; observability and monitoring; CI eval gates; AI for testing (test generation, self-healing, agentic UI testing); career and interview prep
- depth: stated length, hands-on notebooks or code, whether there is a practice target system, assessments, certificate
- whether it is aimed at testers or at developers and ML engineers
- notable strengths and weaknesses

Rules: only report what you verified on a page you fetched; mark anything you could not verify. Do not invent lengths, lesson titles or dates. Do not sign up, log in or submit any form. Be economical with tokens: fetch course outline pages, not every lesson.

Return a compact structured report: one section per offering in the format above, then a short summary table (offering, free status, length, hands-on yes/no, aimed at testers yes/no, topic coverage as a list of the topic labels above). Keep it under about 3,000 words.
````
