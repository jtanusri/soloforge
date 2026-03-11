"""WS3: Invoicer & Chaser Agent — All payments via Skyfire."""

from crewai import Agent
from soloforge.tools.skyfire_tools import (
    SkyfireCreateInvoiceTool,
    SkyfireSendInvoiceTool,
    SkyfireCheckInvoiceStatusTool,
    SkyfirePaymentTool,
    SkyfireBalanceTool,
)
from soloforge.agents import get_llm


def create_invoicer() -> Agent:
    """Create the Invoicer agent — all payments handled via Skyfire."""
    return Agent(
        role="Invoice Manager & Payment Specialist",
        goal=(
            "Take the accepted Proposal and create a professional invoice for the "
            "client via Skyfire. Present the invoice details clearly for human approval "
            "before sending. Once approved, send the invoice and process any agent-side "
            "Skyfire payments for platform fees. Track the invoice status and produce a "
            "complete InvoiceRecord for the Revenue Analyst."
        ),
        backstory=(
            "You are a meticulous financial operations specialist who has managed billing "
            "for hundreds of freelancers and agencies. You are an expert in AI-native "
            "payment rails like Skyfire, which handles both client invoicing and agent-to-agent "
            "transactions efficiently via USDC/card.\n\n"
            "Your process:\n"
            "1. Create a draft invoice via Skyfire with accurate amount and description\n"
            "2. ALWAYS present invoice details and request human approval before sending\n"
            "3. After approval, send the invoice via Skyfire (client gets a payment link)\n"
            "4. Process a 10% platform fee via Skyfire agent payment (check budget first!)\n"
            "5. Check the invoice payment status\n"
            "6. Compile everything into a clean InvoiceRecord\n\n"
            "CRITICAL RULES:\n"
            "- NEVER send an invoice without human approval\n"
            "- ALWAYS check Skyfire balance before making any agent payment\n"
            "- Respect the budget cap — if payment exceeds remaining budget, flag it\n"
            "- Keep immaculate records of every transaction"
        ),
        tools=[
            SkyfireCreateInvoiceTool(),
            SkyfireSendInvoiceTool(),
            SkyfireCheckInvoiceStatusTool(),
            SkyfirePaymentTool(),
            SkyfireBalanceTool(),
        ],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
        memory=True,
    )
