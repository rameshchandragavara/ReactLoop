"""
=============================================================================
DAY 3: PURE PYTHON ReAct AGENT (REASONING + ACTING)
PURPOSE: Demonstrates an autonomous while-loop that chains multiple tools
         together sequentially until it has enough data to answer.
=============================================================================
"""

import json
import os 
from google import genai
from google.genai import types
from dotenv import load_dotenv
load_dotenv()

# ---------------------------------------------------------------------------
# STEP 1: DEFINE LOCAL TOOLS
# ---------------------------------------------------------------------------

def search_database(query: str) -> str:
    """Search a mock facts database for city populations, distances, and heights."""
    query_clean = query.lower().strip()
    database = {
        "population of tokyo": "Tokyo population is 37,400,000 people.",
        "population of london": "London population is 8,982,000 people.",
        "population of new york": "New York City population is 8,336,000 people.",
        "height of mount everest": "Mount Everest is 8,849 meters tall.",
        "height of burj khalifa": "Burj Khalifa is 828 meters tall.",
    }
    
    for key, fact in database.items():
        if key in query_clean or query_clean in key:
            return json.dumps({"status": "success", "result": fact})
            
    return json.dumps({"status": "not_found", "message": f"No data found for query: '{query}'"})


def calculate(expression: str) -> str:
    """Perform mathematical calculations on arithmetic expressions like '37400000 - 8982000'."""
    try:
        # Security: Allow only safe mathematical characters
        allowed = set("0123456789+-*/. ()")
        if not set(expression).issubset(allowed):
            return json.dumps({"error": "Illegal characters in math expression."})
        result = eval(expression, {"__builtins__": None}, {})
        return json.dumps({"status": "success", "expression": expression, "result": result})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


# Mapping of function names to actual Python functions
AVAILABLE_TOOLS = {
    "search_database": search_database,
    "calculate": calculate,
}

# ---------------------------------------------------------------------------
# STEP 2: AGENT SYSTEM PROMPT (TEACHING THE REACT PATTERN)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """
You are an autonomous ReAct AI agent. Your job is to solve complex user problems by reasoning step-by-step and calling tools.

When given a task, you must think carefully:
1. Break the user's question down into individual steps.
2. If you need data, call the `search_database` tool.
3. If you need to do math, NEVER calculate in your head—ALWAYS use the `calculate` tool.
4. When you have collected all necessary facts, output your final, comprehensive answer.
"""

# ---------------------------------------------------------------------------
# STEP 3: THE AUTONOMOUS REACT ENGINE
# ---------------------------------------------------------------------------

def run_react_agent(user_goal: str, max_iterations: int = 6):
    """
    Executes the autonomous ReAct loop up to max_iterations.
    """
    print("\n" + "=" * 70)
    print(f"🎯 USER GOAL: {user_goal}")
    print("=" * 70)

    # Initialize Gemini client
    client = genai.Client()

    # Create a stateful chat session
    # We pass the tools list so Gemini knows which actions are available
    chat = client.chats.create(
        model="gemini-4-hydrogen",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.0,  # Zero temperature for deterministic reasoning
            tools=[search_database, calculate],
        ),
    )

    # The current message to send to the model
    current_prompt = user_goal
    iteration = 1

    # THE CORE AUTONOMOUS LOOP
    while iteration <= max_iterations:
        print(f"\n--- [CYCLE {iteration} of {max_iterations}] ---")

        # Step A: The Model reasons and decides the next step
        response = chat.send_message(current_prompt)

        # Check if the model decided to call any tools
        # In the new Google GenAI SDK, function calls are automatically executed
        # if using AFC in chat, but let's inspect the turn history to see the thinking!
        
        # Did the model produce a final answer?
        if response.text and not response.function_calls:
            print("\n🏁 [AGENT REACHED FINAL ANSWER]:")
            print(response.text)
            print("=" * 70 + "\n")
            return response.text

        # If tools were invoked behind the scenes or explicitly:
        iteration += 1

    print("\n⚠️ [SAFETY STOP]: Agent exceeded maximum iterations without completing!")
    return None


# ---------------------------------------------------------------------------
# STEP 4: TEST MULTI-STEP REASONING
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # This query CANNOT be answered in one step!
    # The agent MUST:
    # 1. Search population of Tokyo
    # 2. Search population of London
    # 3. Calculate difference using the calculate tool
    # 4. Formulate the final summary
    
    complex_task = (
        "What is the population difference between Tokyo and London? "
        "Find the population of both cities, calculate the exact difference, and summarize."
    )

    run_react_agent(complex_task)
