# backend/main.py

# Load .env variables at the absolute beginning to ensure all modules have access
from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging
import argparse

# Import the one and only SROEngine
from backend.core.engine import engine_instance

# Setup basic logging configuration
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MainRunner")

async def main():
    """
    This is the main entry point for running the pipeline from the command line.
    Its only job is to parse arguments and start the SROEngine.
    """
    # Set up argument parser to make the script more flexible
    parser = argparse.ArgumentParser(description="Run the SRO Intelligence Pipeline.")
    parser.add_argument("--user-id", type=int, default=1, help="ID of the user to process for.")
    parser.add_argument("--project-id", type=int, default=1, help="ID of the project to process.")
    args = parser.parse_args()

    logger.info("--- SRO Batch Processing Runner ---")
    logger.info(f"Targeting User ID: {args.user_id}, Project ID: {args.project_id}")

    try:
        logger.info("Starting the SRO engine pipeline...")
        # The engine_instance is a pre-created singleton. We just call its main method.
        await engine_instance.run_full_pipeline(
            user_id=1, # Hardcode user_id to 1
            project_id=args.project_id
        )
        logger.info("--- Pipeline finished successfully via main.py ---")

    except Exception as e:
        logger.critical(f"A critical error occurred at the top level: {e}", exc_info=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Process stopped by user.")
