"""
Utilities for visualizing and debugging the LangGraph workflow
"""
import logging
from typing import Optional, Union
from langgraph.graph import StateGraph
from langgraph.graph.graph import CompiledGraph

logger = logging.getLogger(__name__)

def visualize_graph(graph: Union[StateGraph, CompiledGraph], output_path: Optional[str] = None) -> str:
    """
    Visualize the LangGraph workflow
    
    Args:
        graph: The compiled LangGraph or StateGraph
        output_path: Optional path to save the visualization
        
    Returns:
        Mermaid diagram string
    """
    try:
        # Get the underlying graph structure
        if hasattr(graph, 'get_graph'):
            graph_structure = graph.get_graph()
        else:
            # If it's already a graph structure
            graph_structure = graph
        
        # Try to get the Mermaid diagram
        if hasattr(graph_structure, 'draw_mermaid'):
            mermaid_diagram = graph_structure.draw_mermaid()
        else:
            # Fallback: create a simple text representation
            mermaid_diagram = _create_simple_mermaid(graph_structure)
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(mermaid_diagram)
            logger.info(f"Graph visualization saved to {output_path}")
        
        return mermaid_diagram
    except Exception as e:
        logger.warning(f"Could not generate graph visualization: {e}")
        # Return a basic diagram
        return _create_basic_mermaid()

def _create_simple_mermaid(graph_structure) -> str:
    """Create a simple Mermaid diagram from graph structure"""
    try:
        nodes = list(graph_structure.nodes.keys()) if hasattr(graph_structure, 'nodes') else []
        edges = graph_structure.edges if hasattr(graph_structure, 'edges') else []
        
        mermaid = "graph TD\n"
        for node in nodes:
            mermaid += f"    {node}[{node}]\n"
        for edge in edges:
            mermaid += f"    {edge.source} --> {edge.target}\n"
        
        return mermaid
    except:
        return _create_basic_mermaid()

def _create_basic_mermaid() -> str:
    """Create a basic Mermaid diagram"""
    return """graph TD
    A[map_markets] --> B{markets found?}
    B -->|Yes| C[analyze_market]
    B -->|No| D[handle_no_market]
    C --> E{analysis ok?}
    E -->|Yes| F[gather_research]
    E -->|Retry| A
    E -->|Error| G[handle_error]
    F --> H[synthesize_reasoning]
    H --> I[build_response]
    I --> J[END]
    D --> J
    G --> J"""

def print_graph_structure(graph: Union[StateGraph, CompiledGraph]):
    """Print the graph structure for debugging"""
    try:
        if hasattr(graph, 'get_graph'):
            graph_structure = graph.get_graph()
        else:
            graph_structure = graph
            
        print("\n=== LangGraph Structure ===")
        if hasattr(graph_structure, 'nodes'):
            print(f"Nodes: {list(graph_structure.nodes.keys())}")
        if hasattr(graph_structure, 'edges'):
            print(f"Edges: {graph_structure.edges}")
        print("========================\n")
    except Exception as e:
        logger.warning(f"Could not print graph structure: {e}")

