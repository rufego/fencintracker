import os

import streamlit as st
from dotenv import load_dotenv

from fencingtracker import FencingTracker
from agent import create_fencing_agent


# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()


# ============================================================
# STREAMLIT CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FencingTracker AI",
    page_icon="🤺",
    layout="wide"
)


# ============================================================
# SESSION STATE
# ============================================================

if "tracker" not in st.session_state:
    st.session_state.tracker = None

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "agent" not in st.session_state:
    st.session_state.agent = None

if "messages" not in st.session_state:
    st.session_state.messages = []


# ============================================================
# TITLE
# ============================================================

st.title("🤺 FencingTracker AI")

st.caption(
    "Ask questions about fencers, tournaments, "
    "results and rankings."
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("FencingTracker")

    # --------------------------------------------------------
    # OPEN FENCINGTRACKER
    # --------------------------------------------------------

    if st.button(
        "🔐 Open FencingTracker",
        use_container_width=True
    ):

        try:

            # If an old tracker exists, close it first.

            if st.session_state.tracker is not None:

                try:
                    st.session_state.tracker.close()
                except Exception:
                    pass

            tracker = FencingTracker()

            tracker.login()

            st.session_state.tracker = tracker

            st.session_state.authenticated = False

            st.session_state.agent = None

            st.session_state.messages = []

            st.success(
                "Chromium opened."
            )

            st.info(
                "Log into FencingTracker in the "
                "Chromium window."
            )

        except Exception as e:

            st.error(
                "Could not open FencingTracker."
            )

            st.exception(e)


    # --------------------------------------------------------
    # FINISHED LOGIN
    # --------------------------------------------------------

    if st.session_state.tracker is not None:

        st.divider()

        if st.button(
            "✅ I finished logging in",
            use_container_width=True
        ):

            try:

                # Make sure browser is still alive.

                if not st.session_state.tracker.browser_is_running():

                    st.error(
                        "The Chromium browser is no "
                        "longer running."
                    )

                    st.session_state.authenticated = False

                else:

                    # Create LangChain agent.

                    st.session_state.agent = (
                        create_fencing_agent(
                            st.session_state.tracker
                        )
                    )

                    st.session_state.authenticated = True

                    st.success(
                        "🟢 FencingTracker connected!"
                    )

            except Exception as e:

                st.session_state.agent = None

                st.session_state.authenticated = False

                st.error(
                    "Could not connect the AI agent."
                )

                st.exception(e)


    # --------------------------------------------------------
    # STATUS
    # --------------------------------------------------------

    st.divider()

    st.subheader("Status")

    if st.session_state.tracker is None:

        st.error(
            "🔴 Browser not started"
        )

    elif not st.session_state.authenticated:

        st.warning(
            "🟡 Waiting for login"
        )

    elif st.session_state.agent is None:

        st.warning(
            "🟡 AI agent not ready"
        )

    else:

        st.success(
            "🟢 Ready"


        )


    # --------------------------------------------------------
    # CLEAR CHAT
    # --------------------------------------------------------

    st.divider()

    if st.button(
        "🗑️ Clear Conversation",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.rerun()


# ============================================================
# MAIN STATUS
# ============================================================

if st.session_state.tracker is None:

    st.info(
        "Click **🔐 Open FencingTracker** "
        "to start."
    )

elif not st.session_state.authenticated:

    st.warning(
        "Log into FencingTracker in Chromium, "
        "then click **✅ I finished logging in**."
    )

else:

    st.success(
        "🟢 FencingTracker is connected and ready."
    )


# ============================================================
# SEARCH TEST
# ============================================================

if (
    st.session_state.tracker is not None
    and st.session_state.authenticated
):

    with st.expander(
        "🔎 FencingTracker Search Test"
    ):

        search_name = st.text_input(
            "Fencer name",
            value="Martina Fernandez"
        )

        if st.button(
            "Search FencingTracker"
        ):

            with st.spinner(
                "Searching FencingTracker..."
            ):

                try:

                    result = (
                        st.session_state.tracker
                        .search_fencer(
                            search_name
                        )
                    )

                    results = result.get(
                        "results",
                        []
                    )

                    if results:

                        st.success(
                            f"Found {len(results)} "
                            "profile(s)."
                        )

                        for item in results:

                            st.markdown(
                                f"**{item.get('name', 'Unknown')}**"
                            )

                            st.code(
                                item.get(
                                    "url",
                                    ""
                                )
                            )

                    else:

                        st.warning(
                            "No profile links were found."
                        )

                        page_text = result.get(
                            "text",
                            ""
                        )

                        if page_text:

                            with st.expander(
                                "Search page text"
                            ):

                                st.text(
                                    page_text
                                )

                except Exception as e:

                    st.error(
                        "FencingTracker search failed."
                    )

                    st.exception(e)


# ============================================================
# CHAT HISTORY
# ============================================================

for message in st.session_state.messages:

    role = message["role"]

    content = message["content"]

    with st.chat_message(role):

        st.markdown(content)


# ============================================================
# CHAT INPUT
# ============================================================

question = st.chat_input(
    "Ask about Martina or another fencer..."
)


if question:

    # ========================================================
    # DISPLAY USER MESSAGE
    # ========================================================

    with st.chat_message("user"):

        st.markdown(question)


    # Save user message.

    st.session_state.messages.append(
        {
            "role": "user",
            "content": question
        }
    )


    # ========================================================
    # ASSISTANT RESPONSE
    # ========================================================

    with st.chat_message("assistant"):

        answer = None

        # ----------------------------------------------------
        # CHECK CONNECTION
        # ----------------------------------------------------

        if st.session_state.tracker is None:

            answer = (
                "Please click **Open FencingTracker** "
                "and log in first."
            )

            st.warning(answer)


        elif not st.session_state.authenticated:

            answer = (
                "Please log into FencingTracker and "
                "click **I finished logging in**."
            )

            st.warning(answer)


        elif st.session_state.agent is None:

            answer = (
                "The FencingTracker AI agent is not ready."
            )

            st.error(answer)


        elif not os.getenv(
            "OPENAI_API_KEY"
        ):

            answer = (
                "OPENAI_API_KEY is not configured."
            )

            st.error(answer)


        else:

            try:

                with st.spinner(
                    "🤺 Researching FencingTracker..."
                ):

                    # IMPORTANT:
                    #
                    # Send the COMPLETE conversation
                    # to LangChain.
                    #
                    # This is what gives the agent
                    # conversational memory.

                    response = (
                        st.session_state.agent.invoke(
                            {
                                "messages":
                                    st.session_state.messages
                            }
                        )
                    )


                # ------------------------------------------------
                # Extract final AI response.
                # ------------------------------------------------

                response_messages = response.get(
                    "messages",
                    []
                )

                answer = ""

                for message in reversed(
                    response_messages
                ):

                    message_type = getattr(
                        message,
                        "type",
                        ""
                    )

                    if message_type == "ai":

                        content = getattr(
                            message,
                            "content",
                            ""
                        )

                        # Content can occasionally be a
                        # list of content blocks.

                        if isinstance(
                            content,
                            str
                        ):

                            answer = content

                        elif isinstance(
                            content,
                            list
                        ):

                            parts = []

                            for block in content:

                                if isinstance(
                                    block,
                                    dict
                                ):

                                    text = block.get(
                                        "text",
                                        ""
                                    )

                                    if text:
                                        parts.append(
                                            text
                                        )

                                elif isinstance(
                                    block,
                                    str
                                ):

                                    parts.append(
                                        block
                                    )

                            answer = "\n".join(
                                parts
                            )

                        if answer:
                            break


                if not answer:

                    answer = (
                        "I couldn't obtain an answer "
                        "from the FencingTracker AI agent."
                    )


                # ------------------------------------------------
                # Display answer.
                # ------------------------------------------------

                st.markdown(
                    answer
                )


            except Exception as e:

                answer = (
                    "There was an error while "
                    "running the FencingTracker AI."
                )

                st.error(answer)

                st.exception(e)


    # ========================================================
    # SAVE ASSISTANT MESSAGE
    # ========================================================

    if answer:

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer
            }
        )
