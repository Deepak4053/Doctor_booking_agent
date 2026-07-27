from pathlib import Path
from agents.booking_agent import booking_graph
def save_graph():
    graph = booking_graph.get_graph()
    png = graph.draw_mermaid_png()
    path = Path("langgraph_flow.png")
    path.write_bytes(png)
    print("Graph saved!")

if __name__ == "__main__":
    save_graph()