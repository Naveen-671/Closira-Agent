import uuid
import sys
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from langchain_core.messages import HumanMessage

from src.agent import build_graph

console = Console()


WELCOME_TEXT = (
    "[bold blue]Closira AI Customer Support — Bloom Aesthetics Clinic[/bold blue]\n"
    "[dim]Powered by LangGraph + Groq (llama-3.3-70b-versatile)[/dim]\n"
    "Type your message as a customer. Type [bold]quit[/bold], [bold]exit[/bold], or [bold]bye[/bold] to end the session."
)


def main():
    console.print(Panel.fit(WELCOME_TEXT, border_style="blue"))

    # Initialize the LangGraph agent
    try:
        app = build_graph()
    except Exception as e:
        console.print(f"[bold red]Error initializing agent:[/bold red] {e}")
        console.print("Ensure you have set GROQ_API_KEY in your .env file.")
        sys.exit(1)

    # Create a unique thread for this conversation session
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    escalated = False  # Track if we've been escalated

    console.print(
        "\n[bold blue]AI Agent:[/bold blue] Hello! Welcome to Bloom Aesthetics Clinic. "
        "How can I assist you today?\n"
    )

    while True:
        try:
            user_input = console.input("[bold green]Customer:[/bold green] ")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[bold yellow]Session interrupted.[/bold yellow]")
            break

        if not user_input.strip():
            continue

        is_quit = user_input.lower().strip() in ["quit", "exit", "bye"]

        # If already escalated and not quitting, inform the user
        if escalated and not is_quit:
            console.print(
                "[bold blue]AI Agent:[/bold blue] Your conversation has been transferred "
                "to a human agent. They will be with you shortly. "
                "Type [bold]quit[/bold] to end the session and view the summary.\n"
            )
            continue

        # Override intent to end_conversation if user quits
        input_msg = HumanMessage(content="Goodbye." if is_quit else user_input)

        console.print("[dim]Thinking...[/dim]")

        # Stream the graph execution
        final_state = None
        try:
            for event in app.stream(
                {"messages": [input_msg]}, config=config, stream_mode="values"
            ):
                final_state = event
        except Exception as e:
            console.print(f"[bold red]Error during execution:[/bold red] {e}")
            break

        if final_state and "messages" in final_state and final_state["messages"]:
            latest_msg = final_state["messages"][-1]

            if hasattr(latest_msg, "name") and latest_msg.name == "supervisor":
                # Summary output — render in a styled panel
                console.print()
                console.print(
                    Panel(
                        latest_msg.content,
                        title="[bold magenta]Conversation Summary[/bold magenta]",
                        border_style="magenta",
                    )
                )
            else:
                console.print(f"[bold blue]AI Agent:[/bold blue] {latest_msg.content}\n")

        # Check if escalation was triggered this turn
        if final_state and final_state.get("escalation_flag", False):
            escalated = True

        if is_quit:
            console.print("[bold yellow]Session ended.[/bold yellow]")
            break


if __name__ == "__main__":
    main()
