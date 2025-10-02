#!/usr/bin/env python3
import os
import sys
import subprocess
import tempfile
import json
import logging
import argparse
from pathlib import Path
from typing import Any, Dict, List
from fastmcp import FastMCP
from pydantic import BaseModel
import asyncio

# Imports conditionnels pour HTTP
try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import JSONResponse, FileResponse
    from fastapi.middleware.cors import CORSMiddleware
    import uvicorn
    HTTP_AVAILABLE = True
except ImportError:
    HTTP_AVAILABLE = False

# Configuration locale
OPENSCAD_PATH = "openscad"
OUTPUT_DIR = Path("./output")
EXAMPLES_DIR = Path("./examples")

# Créer les dossiers nécessaires
OUTPUT_DIR.mkdir(exist_ok=True)
EXAMPLES_DIR.mkdir(exist_ok=True)

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialiser FastMCP
mcp = FastMCP("OpenSCAD Universal Server")

# Initialiser FastAPI si disponible
if HTTP_AVAILABLE:
    app = FastAPI(title="OpenSCAD MCP Server", description="Serveur MCP Universel")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# GARDE TOUT TON CODE EXISTANT (ModelParameters, outils, etc.)
class ModelParameters(BaseModel):
    """Paramètres pour la génération de modèles"""
    width: float = 10.0
    height: float = 10.0 
    depth: float = 10.0
    radius: float = 5.0
    segments: int = 20

# [Garde tous tes @mcp.tool() existants - create_basic_shape, render_preview, etc.]
@mcp.tool()
def create_basic_shape(shape_type: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
    # ... ton code existant
    pass

@mcp.tool()
def render_preview(scad_file: str, image_size: str = "800,600") -> Dict[str, Any]:
    # ... ton code existant
    pass

@mcp.tool()
def export_stl(scad_file: str) -> Dict[str, Any]:
    # ... ton code existant
    pass

@mcp.tool()
def list_local_files() -> Dict[str, Any]:
    # ... ton code existant
    pass

@mcp.resource("local_shapes")
def get_local_shapes() -> Dict[str, Any]:
    # ... ton code existant
    pass

def check_openscad_installation() -> bool:
    # ... ton code existant
    pass

# DÉTECTION AUTOMATIQUE DU CLIENT
def detect_client_type() -> str:
    """Détecte automatiquement le type de client LLM"""
    
    # Vérifier les arguments de ligne de commande
    if "--http" in sys.argv or "--lmstudio" in sys.argv:
        return "http"
    
    if "--claude" in sys.argv or "--stdio" in sys.argv:
        return "stdio"
    
    # Détecter via les variables d'environnement
    if os.getenv("MCP_TRANSPORT") == "http":
        return "http"
    
    if os.getenv("MCP_TRANSPORT") == "stdio":
        return "stdio"
    
    # Détecter via le processus parent
    try:
        parent_cmd = os.popen("ps -p %d -o comm=" % os.getppid()).read().strip()
        
        if "lmstudio" in parent_cmd.lower():
            return "http"
        elif "claude" in parent_cmd.lower():
            return "stdio"
    except:
        pass
    
    # Détecter si stdin/stdout sont disponibles
    if sys.stdin.isatty() and sys.stdout.isatty():
        return "http"  # Mode interactif = HTTP
    else:
        return "stdio"  # Mode pipe = STDIO

# ROUTES HTTP CONDITIONNELLES
if HTTP_AVAILABLE:
    @app.get("/")
    async def root():
        return {
            "message": "OpenSCAD MCP Server Universel", 
            "status": "running",
            "supported_clients": ["Claude Desktop", "LM Studio", "Ollama", "Custom"],
            "openscad_available": check_openscad_installation()
        }

    @app.get("/health")
    async def health():
        return {
            "status": "healthy", 
            "openscad_available": check_openscad_installation(),
            "output_dir": str(OUTPUT_DIR.absolute())
        }

    @app.post("/mcp/tools/create_basic_shape")
    async def api_create_shape(shape_type: str, parameters: Dict[str, Any] = None):
        try:
            result = create_basic_shape(shape_type, parameters)
            return JSONResponse(content=result)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/mcp/tools/render_preview")
    async def api_render_preview(scad_file: str, image_size: str = "800,600"):
        try:
            result = render_preview(scad_file, image_size)
            return JSONResponse(content=result)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

# FONCTION MAIN UNIVERSELLE
def main():
    """Lance le serveur MCP en mode adaptatif."""
    
    # Parser les arguments
    parser = argparse.ArgumentParser(description="Serveur MCP OpenSCAD Universel")
    parser.add_argument("--mode", choices=["auto", "stdio", "http"], default="auto",
                       help="Mode de transport (auto=détection automatique)")
    parser.add_argument("--port", type=int, default=8000,
                       help="Port pour le mode HTTP")
    parser.add_argument("--host", default="127.0.0.1",
                       help="Host pour le mode HTTP")
    
    args = parser.parse_args()
    
    # Vérifier l'installation d'OpenSCAD
    if not check_openscad_installation():
        logger.error("OpenSCAD n'est pas installé ou non accessible")
        return
    
    # Déterminer le mode de transport
    if args.mode == "auto":
        transport_mode = detect_client_type()
        logger.info(f"🔍 Mode détecté automatiquement: {transport_mode}")
    else:
        transport_mode = args.mode
        logger.info(f"🎯 Mode forcé: {transport_mode}")
    
    # Lancer selon le mode
    if transport_mode == "stdio":
        logger.info("📡 Mode STDIO (Claude Desktop, Cursor, etc.)")
        logger.info(f"📁 Dossier de sortie: {OUTPUT_DIR.absolute()}")
        mcp.run(transport="stdio")
        
    elif transport_mode == "http":
        if not HTTP_AVAILABLE:
            logger.error("❌ Dépendances HTTP manquantes. Installez: pip install fastapi uvicorn")
            return
            
        logger.info("🌐 Mode HTTP (LM Studio, API REST, etc.)")
        logger.info(f"📁 Dossier de sortie: {OUTPUT_DIR.absolute()}")
        logger.info(f"🔗 URL: http://{args.host}:{args.port}")
        logger.info(f"📋 Documentation: http://{args.host}:{args.port}/docs")
        
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")

if __name__ == "__main__":
    main()
