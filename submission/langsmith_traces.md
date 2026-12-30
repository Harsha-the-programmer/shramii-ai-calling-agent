# LangSmith traces

| Trace | Public link | What it shows |
|---|---|---|
| ✅ Successful | [Open the successful trace](https://aws.smith.langchain.com/public/b30fa5c4-2e11-4101-9bdc-801453620b5a/r) | A customer confirms the visit and asks "Can I pay by UPI?". The system reads the details, answers from the FAQ and confirms the visit |
| ❌ Failed | [Open the failed trace](https://aws.smith.langchain.com/public/07671863-d5dc-43e1-b035-b599a93822ef/r) | The AI model call fails, and the case goes to a human |

**The failure was triggered on purpose** with `python main.py fail-demo`, which uses a model name that does not exist.

In the failed trace, open `detail_agent` and then `ChatGroq` to see the error. The top line says "success" because the program caught the error, saved it and sent the case to a human instead of crashing.
