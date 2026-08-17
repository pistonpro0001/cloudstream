import os
import requests
from bs4 import BeautifulSoup

# ==========================================
# ALPHABET LOADING & ENCODING
# ==========================================

def load_alphabet_from_file(file_path: str = "alphabet.txt") -> list:
    """
    Reads alphabet.txt line-by-line.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Could not find '{file_path}'. Please make sure it's in the same folder as this script!"
        )
        
    alphabet_list = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            char = line.replace("\n", "").replace("\r", "")
            alphabet_list.append(char)
            
    return alphabet_list

try:
    ALPHABET = load_alphabet_from_file("alphabet.txt")
except FileNotFoundError as e:
    print(f"Warning: {e}")
    print("Falling back to internal string representation...")
    ALPHABET = [""] * 9 + list(r"`1234567890-=~!@#$%^&*()_+qwertyuiop[]\{}|asdfghjkl;':zxcvbnm,. /<>?}")


def encode_string_to_numbers(text: str) -> str:
    """
    Encodes a text string into a 2-digit numeric string using Scratch 1-indexed logic.
    """
    encoded_output = ""
    for char in text:
        try:
            scratch_index = ALPHABET.index(char) + 1
            encoded_output += f"{scratch_index:02d}"
        except ValueError:
            encoded_output += "00"
    return encoded_output

def decode_numbers_to_string(numeric_string: str) -> str:
    """
    Takes a 2-digit numeric string and converts it back into text
    """
    decoded_output = ""
    numeric_string = str(numeric_string)
    
    for i in range(0, len(numeric_string), 2):
        two_digit_pair = numeric_string[i:i+2]
        
        try:
            scratch_index = int(two_digit_pair)
            
            if scratch_index == 0:
                decoded_output += "?" 
                continue
                
            python_index = scratch_index - 1
            
            decoded_output += ALPHABET[python_index]
            
        except (ValueError, IndexError):
            decoded_output += "?"
            
    return decoded_output