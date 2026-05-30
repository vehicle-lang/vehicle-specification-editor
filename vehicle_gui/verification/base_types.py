"""
Module base_types.py

This module contains the base classes for the node editor framework.

"""

from typing import Any
from enum import Enum


# Core enumerations
class SocketType(Enum):
    """Socket type enumeration"""
    INPUT = 0
    OUTPUT = 1


class Socket:
    """Base socket class for block connections"""
    def __init__(self, socket_type, block):
        self.s_type = socket_type
        self.block_ref = block
        self.graphics = None  # Reference to SocketGraphics instance
        self.socket_graphics = None  # Legacy reference to SocketGraphics instance
        self.edges = []  # List of connected edges


class Edge:
    """Base edge class for connecting blocks"""
    def __init__(self, start_socket, end_socket):
        self.id = id(self)
        self.start_skt = start_socket
        self.end_skt = end_socket
        self.view_dim = True
        self.graphics = None  # Reference to EdgeGraphics instance
        self.edge_graphics = None  # Legacy reference to EdgeGraphics instance
        
        # Add this edge to the sockets
        start_socket.edges.append(self)
        end_socket.edges.append(self)
    
    def update_graphics_position(self):
        """Update the graphics position of this edge"""
        if self.graphics and self.start_skt.block_ref.graphics and self.end_skt.block_ref.graphics:
            start_pos = self.start_skt.block_ref.graphics.pos()
            end_pos = self.end_skt.block_ref.graphics.pos()
            start_graphics = self.start_skt.block_ref.graphics
            end_graphics = self.end_skt.block_ref.graphics
            
            # Source socket is at bottom center of source block
            start_x = start_pos.x() + start_graphics.width / 2
            start_y = start_pos.y() + start_graphics.height
            
            # Target socket is at top center of target block  
            end_x = end_pos.x() + end_graphics.width / 2
            end_y = end_pos.y()
            
            self.graphics.src_pos = [start_x, start_y]
            self.graphics.dest_pos = [end_x, end_y]
            self.graphics.update_path()
            
            # Force graphics updates to ensure the edge is rendered correctly
            self.graphics.update()
            self.graphics.prepareGeometryChange()


class Scene:
    """Base scene class for managing blocks and edges"""
    def __init__(self):
        self.blocks = {}
        self.edges = {}
        self.counter = 0
    
    def add_block(self, block):
        """Add a block to the scene"""
        block.id = self.counter
        block.scene_ref = self
        self.blocks[self.counter] = block
        self.counter += 1
        return block
    
    def connect_blocks(self, source_block, target_block):
        """Connect two blocks in the verification workflow"""
        source_socket = next((s for s in source_block.sockets if s.s_type == SocketType.OUTPUT), None)
        target_socket = next((s for s in target_block.sockets if s.s_type == SocketType.INPUT), None)
        
        if source_socket and target_socket:
            edge = Edge(source_socket, target_socket)
            self.edges[edge.id] = edge
            return edge
        return None


# Utility functions
def get_classname(obj: Any) -> str:
    """Get the class name of an object"""
    return obj.__class__.__name__
