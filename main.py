"""Entry point for the Web2BigTable multi-agent workflow."""

import asyncio
import os
import sys

from dotenv import load_dotenv
from orchestrator.llm_config import build_chat_model, build_worker_env
from orchestrator.orchestrator_agent import OrchestratorAgent

load_dotenv()

ROOT = os.path.dirname(__file__)
WORKBOARD_PATH = os.path.join(ROOT, "Memento-S", "workspace", ".workboard.md")

# Ensure Memento-S is on the import path for workboard cleanup
sys.path.insert(0, os.path.join(ROOT, "Memento-S"))


async def main():
    # Clean up old workboard from previous runs
    try:
        if os.path.exists(WORKBOARD_PATH):
            os.remove(WORKBOARD_PATH)
    except Exception:
        pass  # Non-fatal

    model = build_chat_model(role="orchestrator", temperature=0.0)
    env = build_worker_env(frozen_worker_skills=True)
    orchestrator = OrchestratorAgent(model=model, env=env)

    await orchestrator.start()
    try:
        task = input("Enter your task: ")
        result = await orchestrator.run(task)
        print("\n=== Final Result ===")
        print(result["output"])
    finally:
        await orchestrator.close()


if __name__ == "__main__":
    asyncio.run(main())
