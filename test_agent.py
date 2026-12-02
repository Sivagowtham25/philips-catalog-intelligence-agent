
from src.agents.groq_agent import ask_agent

question = (
    "Check option EO-10001 for Denmark. "
    "Is a price available? Compare the price record "
    "with the sales information."
)

answer = ask_agent(question)

print("\n===== GROQ AGENT RESPONSE =====\n")
print(answer)
