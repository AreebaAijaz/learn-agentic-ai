
from database import Book_Database
from agents import Agent, Runner, ModelSettings, function_tool, input_guardrail , GuardrailFunctionOutput , InputGuardrailTripwireTriggered

from agents.run import RunContextWrapper
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()


class UserContext(BaseModel):
    name: str
    member_id: Optional[int]


class TimingsError(Exception):
    def __init__(self, message="The library is currently closed. It operates from 9 AM to 5 PM."):
        super().__init__(message)

@function_tool
def search_book(book_name: str):
    if book_name in Book_Database:
        return "The book exists in the library."
    else:
        return "The book you want doesn't exist."


@function_tool
def check_availability(book_name: str):
    if book_name in Book_Database and Book_Database[book_name] > 0:
        return "The book is available."
    else:
        return "We are out of stock for your desired book."


@function_tool
def library_timings():
    current_hour = datetime.now().hour
    if 9 <= current_hour < 17:
        return "The library is open."
    else:
        raise TimingsError()


@function_tool
def member_info(ctx: RunContextWrapper[UserContext]):
    if ctx.context.member_id:
        return f"Welcome {ctx.context.name}, your member ID is {ctx.context.member_id}."
    else:
        return "You're not a registered library member."



guardrail_input_agent = Agent(
    name="Guardrail Assistant",
    instructions=(
        "Your task is to determine if the user input is relevant to the library. "
        "You should respond only with one word: 'yes' if the input is related to the library "
        "(such as book searches, availability, timings), or 'no' if it is not related to the library."
    )
)


@input_guardrail
async def guardrail_input_function(context, agent: Agent, user_input: str) -> GuardrailFunctionOutput:
    result = await Runner.run(guardrail_input_agent, user_input)
    final_output = result.final_output.strip().lower()
    return GuardrailFunctionOutput(
        output_info = final_output,
        tripwire_triggered=(final_output != "yes")
    )



agent = Agent(
    name="Library Assistant",
    instructions=(
        "You are a library assistant who helps users with book searches, availability checks, and library timings. "
        "Always use the provided tools to answer user queries instead of relying on assumptions. "
        "If a user asks about whether the library is currently open, use the `library_timings` tool to check the actual time."
    ),    tools=[search_book, check_availability, library_timings,  member_info],
    input_guardrails=[guardrail_input_function]
)


# Sample user context
user_context = UserContext(name="Areeba", member_id=123)

prompt = input(f"Hello {user_context.name}! Welcome to the Books Library. How may I assist you today? ")
result = Runner.run_sync(agent, prompt, context=user_context)
print(result.final_output)




