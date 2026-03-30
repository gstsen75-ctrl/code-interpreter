import io
import os
import contextlib
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

_grand_agent = None

def get_grand_agent():
    global _grand_agent
    if _grand_agent is None:
        from langchain import hub
        from langchain_core.tools import Tool
        from langchain_experimental.agents import create_csv_agent
        from langchain_openai import ChatOpenAI
        from langchain.agents import create_react_agent, AgentExecutor
        from langchain_experimental.tools import PythonREPLTool

        base_prompt = hub.pull("langchain-ai/react-agent-template")

        python_agent = AgentExecutor(
            agent=create_react_agent(
                prompt=base_prompt.partial(instructions=(
                    "You are an agent designed to write and execute python code to answer questions. "
                    "You have access to a python REPL. Always run code to get the final answer. "
                    "If you can't write code to answer, return \"I don't know\"."
                )),
                tools=[PythonREPLTool()],
                llm=ChatOpenAI(temperature=0, model="gpt-4-turbo"),
            ),
            tools=[PythonREPLTool()],
            verbose=True,
        )

        csv_path = os.path.join(os.path.dirname(__file__), "episode_info.csv")
        csv_agent = create_csv_agent(
            llm=ChatOpenAI(temperature=0, model="gpt-4-turbo"),
            path=csv_path,
            verbose=True,
            allow_dangerous_code=True,
        )

        tools = [
            Tool(
                name="Python Agent",
                func=python_agent.invoke,
                description="Use for general computation, data analysis, or anything requiring Python code execution. Does NOT accept raw code as input — describe what you need in plain English.",
            ),
            Tool(
                name="CSV Agent",
                func=csv_agent.invoke,
                description="Use to answer questions about the episode_info.csv file — seasons, episodes, titles, and related statistics.",
            ),
        ]

        _grand_agent = AgentExecutor(
            agent=create_react_agent(
                prompt=base_prompt.partial(instructions=""),
                tools=tools,
                llm=ChatOpenAI(temperature=0, model="gpt-4-turbo"),
            ),
            tools=tools,
            verbose=True,
        )

    return _grand_agent


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json()
    question = (data or {}).get("question", "").strip()
    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    try:
        log_buf = io.StringIO()
        with contextlib.redirect_stdout(log_buf):
            result = get_grand_agent().invoke({"input": question})

        log = log_buf.getvalue()
        answer = result.get("output", "No answer generated.")

        if "CSV Agent" in log:
            agent_used = "csv"
        elif "Python Agent" in log:
            agent_used = "python"
        else:
            agent_used = "unknown"

        return jsonify({
            "answer": answer,
            "agent_used": agent_used,
        })

    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5002)
