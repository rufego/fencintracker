import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool


def create_fencing_agent(tracker):
    """
    Create the LangChain agent that uses the authenticated
    FencingTracker browser.
    """

    # ============================================================
    # TOOL: SEARCH FENCER
    # ============================================================

    @tool
    def search_fencer(name: str) -> str:
        """
        Search FencingTracker for a fencer by name.
        Returns matching fencer profiles.
        """

        try:
            result = tracker.search_fencer(name)

            results = result.get("results", [])

            if not results:
                page_text = result.get("text", "")

                return (
                    "No matching FencingTracker profiles "
                    "were found.\n\n"
                    "Search page text:\n"
                    f"{page_text[:12000]}"
                )

            output = [
                "FencingTracker search results:"
            ]

            for item in results:
                fencer_name = item.get(
                    "name",
                    "Unknown"
                )

                url = item.get(
                    "url",
                    ""
                )

                output.append(
                    f"- {fencer_name}: {url}"
                )

            return "\n".join(output)

        except Exception as e:
            return (
                "FencingTracker search failed:\n"
                f"{type(e).__name__}: {e}"
            )

    # ============================================================
    # TOOL: GET FENCER PROFILE
    # ============================================================

    @tool
    def get_fencer_profile(url: str) -> str:
        """
        Retrieve information from a FencingTracker
        fencer profile URL.
        """

        try:
            if "fencingtracker.com" not in url.lower():
                return (
                    "Only fencingtracker.com URLs "
                    "are allowed."
                )

            text = tracker.get_profile(url)

            if not text.strip():
                return (
                    "FencingTracker returned an "
                    "empty profile."
                )

            return text[:40000]

        except Exception as e:
            return (
                "Could not retrieve the FencingTracker "
                "profile:\n"
                f"{type(e).__name__}: {e}"
            )

    # ============================================================
    # TOOL: GET MARTINA PROFILE
    # ============================================================

    @tool
    def get_martina_profile() -> str:
        """
        Retrieve Martina Fernandez's FencingTracker profile.
        """

        try:
            text = tracker.get_martina_profile()

            if not text.strip():
                return (
                    "Martina's FencingTracker profile "
                    "returned no text."
                )

            return text[:40000]

        except Exception as e:
            return (
                "Could not retrieve Martina's profile:\n"
                f"{type(e).__name__}: {e}"
            )

    # ============================================================
    # OPENAI API KEY
    # ============================================================

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured."
        )

    # ============================================================
    # MODEL
    # ============================================================

    model = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0
    )

    # ============================================================
    # SYSTEM PROMPT
    # ============================================================

    system_prompt = """
You are FencingTracker AI.

Your job is to answer questions about fencing using
information retrieved from FencingTracker.

You have access to an authenticated browser through
your FencingTracker tools.

============================================================
CONVERSATION MEMORY
============================================================

You MUST use the previous messages in the conversation.

The user may ask follow-up questions such as:

"What was Martina's best result?"

followed by:

"Who was she fencing?"

You must understand that "she" refers to Martina and
that the second question refers to the result discussed
in the previous answer.

Do NOT ask the user to repeat information that is
already available in the conversation.

Resolve references such as:

- she
- her
- he
- his
- they
- them
- that result
- that tournament
- that event
- that match
- the opponent
- the first match
- the second match
- that competition

using the previous conversation.

============================================================
FENCINGTRACKER
============================================================

When information is needed from FencingTracker:

1. Search for the fencer if necessary.

2. Identify the correct profile.

3. Retrieve the profile.

4. Use the retrieved information to answer.

For Martina Fernandez, you can use the
get_martina_profile tool.

Never invent:

- results
- rankings
- ratings
- opponents
- tournaments
- scores
- dates
- placements

If the available information is insufficient, say so.

============================================================
FOLLOW-UP QUESTIONS
============================================================

Consider this conversation:

User:
"What was Martina's best result?"

Assistant:
"Her best result was 1st place at Tournament X."

User:
"Who was she fencing?"

The correct interpretation is:

"Who did Martina fence at Tournament X?"

You should use the previous conversation to identify
Tournament X.

If more information is required, retrieve it from
FencingTracker rather than asking the user to repeat
the context.

============================================================
ANSWER STYLE
============================================================

Give clear, concise answers.

When useful, include:

- tournament
- date
- weapon
- category
- placement
- opponent
- score

Only include information supported by FencingTracker
or by the conversation.

Do not make up missing information.
"""

    # ============================================================
    # CREATE LANGCHAIN AGENT
    # ============================================================

    agent = create_agent(
        model=model,
        tools=[
            search_fencer,
            get_fencer_profile,
            get_martina_profile
        ],
        system_prompt=system_prompt
    )

    return agent

