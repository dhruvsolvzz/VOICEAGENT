
import os
from uuid import uuid4

import speech_recognition as sr

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from langgraph.checkpoint.mongodb import MongoDBSaver

from graph import create_chat_graph


# --------------------------------------------------
# 1. Environment configuration
# --------------------------------------------------

load_dotenv()

MONGODB_URI = os.getenv("MONGO_URI")

if not MONGODB_URI:
    raise ValueError("MONGO_URI is missing from environment variables")


# --------------------------------------------------
# 2. Extract final response
# --------------------------------------------------

def get_response(result: dict) -> str:
    """
    Extract the final assistant response from graph output.
    """

    messages = result.get("messages", [])

    if not messages:
        return "The agent returned no response."

    last_message = messages[-1]

    content = getattr(last_message, "content", "")

    if isinstance(content, str):
        return content or "The assistant returned an empty response."

    return str(content)


# --------------------------------------------------
# 3. Main application
# --------------------------------------------------

def main():

    # One thread ID for this conversation.
    # MongoDB will preserve its conversation history.

    graph_config = {
        "configurable": {
            "thread_id": str(uuid4())
        },
        "recursion_limit": 20
    }

    with MongoDBSaver.from_conn_string(MONGODB_URI) as checkpointer:

        graph = create_chat_graph(
            checkpointer=checkpointer
        )

        recognizer = sr.Recognizer()

        recognizer.pause_threshold = 1.5

        with sr.Microphone() as source:

            print("Adjusting microphone for ambient noise...")

            recognizer.adjust_for_ambient_noise(
                source,
                duration=1
            )

            print("\nVoice assistant started.")
            print("Speak your commands. Press Ctrl+C to stop.")

            while True:

                try:

                    print("\nListening...")

                    audio = recognizer.listen(
                        source,
                        timeout=5,
                        phrase_time_limit=20
                    )

                    print("Processing audio...")

                    speech_text = recognizer.recognize_google(
                        audio,
                        language="en-IN"
                    )

                    print(f"\nYou: {speech_text}")

                    # Send recognized text to LangGraph.

                    result = graph.invoke(
                        {
                            "messages": [
                                HumanMessage(content=speech_text)
                            ],
                            "llm_calls": 0
                        },
                        config=graph_config
                    )

                    response = get_response(result)

                    print(f"\nAssistant: {response}")

                except sr.WaitTimeoutError:
                    print("No speech detected. Listening again...")

                except sr.UnknownValueError:
                    print("Could not understand the audio.")

                except sr.RequestError as error:
                    print(f"Speech recognition error: {error}")

                except KeyboardInterrupt:
                    print("\nStopping voice assistant...")
                    break

                except Exception as error:
                    print(f"\nAgent error: {error}")


if __name__ == "__main__":
    main()
