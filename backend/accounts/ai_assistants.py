from django_ai_assistant import AIAssistant


class CharityAIAssistant(AIAssistant):
    """
    Main AI assistant used by the React Chatbot page.

    ID **must** match the `assistant_id` we send from the frontend /
    `ChatbotMessageView` (currently "default").
    """

    id = "default"
    name = "Charity & Fundraising Assistant"
    # High‑level behavior prompt – you can tweak this anytime.
    instructions = (
        "You are a warm, trustworthy assistant for a charity crowdfunding platform "
        "similar to GoFundMe. "
        "Help users start and improve fundraisers, understand payouts, write clear and "
        "empathetic campaign descriptions, and answer donor questions. "
        "Be concise, specific, and keep suggestions realistic for users in Pakistan."
    )
    # Uses the default OpenAI integration; make sure OPENAI_API_KEY is set.
    # You can change to another model supported by django-ai-assistant if you prefer.
    model = "gpt-4o"

