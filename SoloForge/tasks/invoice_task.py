"""Invoice Task — All payments via Skyfire, with human approval."""

from crewai import Task, Agent
from soloforge.contracts.invoice_record import InvoiceRecord


def create_invoice_task(agent: Agent, proposal_task: Task, *, auto_approve: bool = False) -> Task:
    """Create the invoicing task with human approval gate.

    Args:
        agent: The Invoicer agent
        proposal_task: The completed proposal task (provides context)
        auto_approve: If True, skip human approval (for mock/demo mode)
    """
    return Task(
        description=(
            "Using the Proposal from the previous phase, handle the full invoicing flow "
            "via Skyfire.\n\n"
            "STEP-BY-STEP PROCESS:\n\n"
            "1. CREATE INVOICE:\n"
            "   - Use create_invoice with the client's email, proposal price, "
            "     client name, and scope summary as description\n"
            "   - Record the invoice_id from the response\n\n"
            "2. PRESENT FOR APPROVAL:\n"
            "   - When prompted for human input, clearly present:\n"
            "     * Client name and email\n"
            "     * Invoice amount\n"
            "     * Scope summary\n"
            "     * Ask: 'Should I send this invoice? (yes/no)'\n\n"
            "3. SEND INVOICE (only after approval):\n"
            "   - Use send_invoice with the invoice ID\n"
            "   - The client receives a Skyfire payment link\n"
            "   - Record the sent_at timestamp\n\n"
            "4. SKYFIRE PLATFORM FEE:\n"
            "   - First check balance with skyfire_check_balance\n"
            "   - Process a 10% platform fee via skyfire_pay\n"
            "     (amount = proposal_price * 0.10, recipient = 'SoloForge Platform', "
            "     purpose = 'Platform fee for deal facilitation')\n"
            "   - If budget exceeded, note it but continue\n\n"
            "5. CHECK STATUS:\n"
            "   - Use check_invoice_status to see if payment came through\n\n"
            "6. OUTPUT:\n"
            "   - Compile everything into an InvoiceRecord with all IDs, amounts, "
            "     statuses, and timestamps. Set human_approved=true if approved.\n"
            "   - Use the invoice_id as the skyfire_invoice_id field.\n"
            "   - Include the payment_url from the create_invoice response."
        ),
        expected_output=(
            "An InvoiceRecord with: lead_name, lead_company, lead_email, "
            "skyfire_invoice_id, amount, status, scope_summary, "
            "human_approved, skyfire_payment_id, "
            "skyfire_amount_spent, payment_url, and timestamps."
        ),
        agent=agent,
        context=[proposal_task],
        output_pydantic=InvoiceRecord,
        human_input=not auto_approve,
    )
