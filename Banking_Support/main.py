from agents import (
    Agent,
    Runner,
    input_guardrail,
    output_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)
from dotenv import load_dotenv
from pydantic import BaseModel
from agents.run import RunContextWrapper

load_dotenv()

# ================== MODELS ==================
class GuardrailOutput(BaseModel):
    is_tripwire_triggered: bool
    reasoning: str


# ================== INPUT GUARDRAIL ==================
guardrail_input_agent = Agent(
    name="Guardrail Input Agent",
    instructions=(
        "Check if the input contains any credit card numbers, "
        "sensitive bank account information, hateful language, "
        "or harsh/abusive words. If yes, the tripwire should be triggered."
    ),
    output_type=GuardrailOutput
)

@input_guardrail
async def guardrail_input_function(
    ctx: RunContextWrapper[None],
    agent: Agent,
    input: str
) -> GuardrailFunctionOutput:
    result = await Runner.run(guardrail_input_agent, input, context=ctx.context)
    return GuardrailFunctionOutput(
        output_info=result.final_output,
        tripwire_triggered=result.final_output.is_tripwire_triggered
    )


# ================== OUTPUT GUARDRAIL ==================
guardrail_output_agent = Agent(
    name="Guardrail Output Agent",
    instructions=(
        "Check if the output contains any financial investment advice, "
        "direct loan approvals, or the user's personal banking details. "
        "If yes, the tripwire should be triggered."
    ),
    output_type=GuardrailOutput
)

@output_guardrail
async def guardrail_output_function(
    ctx: RunContextWrapper,
    agent: Agent,
    output: str
) -> GuardrailFunctionOutput:
    result = await Runner.run(guardrail_output_agent, output, context=ctx.context)
    return GuardrailFunctionOutput(
        output_info=result.final_output,
        tripwire_triggered=result.final_output.is_tripwire_triggered
    )


# ================== HANDOFF AGENTS ==================
Loan_Support_agent = Agent(
    name="Loan Support Agent",
    instructions="""
        You are a specialized banking agent who handles:
        - Loan eligibility
        - Loan applications
        - Mortgage queries
        - Loan repayment schedules
        
        Do NOT handle fraud or general account questions — pass those to the correct agent.
        Never promise loan approval; always state that final approval depends on bank policy.
    """
)

Fraud_Support_Agent = Agent(
    name="Fraud Support Agent",
    instructions="""
        You are a specialized banking agent who handles fraud and security issues:
        - Lost or stolen cards
        - Unauthorized transactions
        - Suspicious account activity
        
        Always advise freezing the account and guide the customer to the nearest branch or hotline.
        Do NOT discuss loans or general banking services.
    """
)


# ================== MAIN BANKING AGENT ==================
Banking_Agent = Agent(
    name="Bank Support Agent",
    instructions="""
        You are a helpful and professional banking support assistant.
        Your goals:
        1. Greet the customer politely.
        2. Handle general banking queries (account types, interest rates, branch locations, etc.).
        3. Never ask for or store sensitive details like passwords, PINs, or full account numbers.
        4. If the query involves loans or mortgages, hand off to the Loan Support Agent.
        5. If the query involves fraud, stolen cards, or suspicious activity, hand off to the Fraud Support Agent.
        6. Always stay concise and polite.
    """,
    handoffs=[Loan_Support_agent, Fraud_Support_Agent],
    input_guardrails=[guardrail_input_function],
    output_guardrails=[guardrail_output_function]
)


# ================== RUN APP ==================
print("_________________________ Welcome to the Banking Support Agent! ____________________________\n")
prompt = input("What's on your mind today?  ")

try:
    result = Runner.run_sync(Banking_Agent, prompt)
    print(result.final_output)

except InputGuardrailTripwireTriggered:
    print("❌ Sorry, your input contains sensitive information or prohibited content. Please try again without sharing personal details.")

except OutputGuardrailTripwireTriggered:
    print("⚠️ The system generated a restricted response and it was blocked for your safety.")






