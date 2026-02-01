"""
LLM Client Module - Handles all communication with Google Gemini API.
All LLM calls are isolated in this module.
Uses manual JSON parsing with Pydantic validation for reliable outputs.
"""

import os
import json
import re
from typing import Optional, Type, TypeVar
from dotenv import load_dotenv
import google.generativeai as genai
from pydantic import BaseModel
from prompts import SYSTEM_PROMPT

# Load environment variables from .env file
# Try multiple locations: current directory, parent directory, ai_judge directory
load_dotenv()  # Current directory
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))  # Same directory as this file
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))  # Parent directory

T = TypeVar('T', bound=BaseModel)


def clean_json_response(text: str) -> str:
    """
    Clean LLM response to extract valid JSON.
    Handles markdown code blocks, extra text, and common issues.
    """
    if not text:
        return "{}"
    
    # Remove markdown code blocks
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    
    # Find JSON object
    match = re.search(r'\{[\s\S]*\}', text)
    if match:
        text = match.group(0)
    
    # Fix common issues
    # Remove trailing commas before } or ]
    text = re.sub(r',(\s*[}\]])', r'\1', text)
    
    return text.strip()


def parse_json_with_fallback(text: str, model_class: Type[T]) -> T:
    """
    Parse JSON text into a Pydantic model with multiple fallback strategies.
    """
    cleaned = clean_json_response(text)
    
    try:
        # First try: direct parsing
        data = json.loads(cleaned)
        return model_class(**data)
    except json.JSONDecodeError as e:
        print(f"[WARN] JSON decode error: {e}")
    except Exception as e:
        print(f"[WARN] Pydantic validation error: {e}")
    
    # Second try: extract fields using regex
    try:
        data = extract_fields_regex(text, model_class)
        if data:
            return model_class(**data)
    except Exception as e:
        print(f"[WARN] Regex extraction failed: {e}")
    
    raise ValueError(f"Failed to parse LLM response into {model_class.__name__}")


def extract_fields_regex(text: str, model_class: Type[T]) -> dict:
    """
    Extract fields from text using regex patterns.
    Fallback when JSON parsing fails.
    """
    data = {}
    
    # Get field names from model
    field_names = list(model_class.model_fields.keys())
    
    for field in field_names:
        # Try to find "field": "value" or "field": value patterns
        patterns = [
            rf'"{field}"\s*:\s*"([^"]*)"',  # String value
            rf'"{field}"\s*:\s*(\d+\.?\d*)',  # Number value
            rf'"{field}"\s*:\s*(true|false)',  # Boolean value
            rf"'{field}'\s*:\s*'([^']*)'",  # Single-quoted string
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1)
                # Convert boolean strings
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                # Convert numbers
                elif re.match(r'^\d+\.?\d*$', str(value)):
                    value = float(value) if '.' in str(value) else int(value)
                data[field] = value
                break
    
    return data


class LLMClient:
    """
    Client for interacting with Google Gemini API.
    Uses JSON mode with manual Pydantic validation.
    """
    
    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-2.0-flash"):
        """Initialize the LLM client."""
        self.api_key = api_key or os.environ.get("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API key required. Set GOOGLE_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        # Configure the API
        genai.configure(api_key=self.api_key)
        
        # Store model name
        self.model_name = model_name
        
        # Initialize model with system prompt
        self.model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=SYSTEM_PROMPT
        )
        
        # Generation config - request JSON but don't enforce schema
        self.generation_config = genai.GenerationConfig(
            temperature=0.1,
            top_p=0.95,
            max_output_tokens=1024,
            response_mime_type="application/json",
        )
    
    def generate(self, prompt: str) -> str:
        """Generate a raw text response from the LLM."""
        try:
            response = self.model.generate_content(
                prompt,
                generation_config=self.generation_config
            )
            return response.text
        except Exception as e:
            print(f"[ERROR] LLM API call failed: {e}")
            raise
    
    def generate_structured(self, prompt: str, response_schema: Type[T]) -> T:
        """
        Generate a structured response validated by Pydantic.
        
        Uses JSON mode + manual parsing + Pydantic validation.
        This is more reliable than Gemini's native schema enforcement.
        """
        try:
            # Get raw JSON response
            response_text = self.generate(prompt)
            
            # Parse and validate with Pydantic
            return parse_json_with_fallback(response_text, response_schema)
            
        except Exception as e:
            print(f"[ERROR] Structured LLM call failed: {e}")
            raise
    
    def generate_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """Generate a response with retry logic."""
        last_error = None
        for attempt in range(max_retries):
            try:
                return self.generate(prompt)
            except Exception as e:
                last_error = e
                print(f"[WARN] Attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    print("[INFO] Retrying...")
        raise last_error
    
    def generate_structured_with_retry(
        self, 
        prompt: str, 
        response_schema: Type[T], 
        max_retries: int = 3
    ) -> T:
        """Generate a structured response with retry logic."""
        last_error = None
        for attempt in range(max_retries):
            try:
                return self.generate_structured(prompt, response_schema)
            except Exception as e:
                last_error = e
                print(f"[WARN] Structured attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    print("[INFO] Retrying...")
        raise last_error


# Global client instance
_client: Optional[LLMClient] = None


def get_llm_client(api_key: Optional[str] = None) -> LLMClient:
    """Get or create the global LLM client instance."""
    global _client
    if _client is None:
        _client = LLMClient(api_key=api_key)
    return _client


def call_llm(prompt: str, api_key: Optional[str] = None) -> str:
    """Convenience function to call the LLM."""
    client = get_llm_client(api_key)
    return client.generate_with_retry(prompt)


def call_llm_structured(
    prompt: str, 
    response_schema: Type[T], 
    api_key: Optional[str] = None
) -> T:
    """
    Call the LLM with structured output (Pydantic validation).
    
    Uses JSON mode + manual parsing for maximum compatibility.
    """
    client = get_llm_client(api_key)
    return client.generate_structured_with_retry(prompt, response_schema)
