#!/usr/bin/env python3
"""
Simple program that adds two numbers provided as command line arguments.
Usage: python add_numbers.py 2 3
"""
import sys


def main():
    if len(sys.argv) != 3:
        print("Usage: python add_numbers.py <num1> <num2>")
        return
    try:
        a = float(sys.argv[1])
        b = float(sys.argv[2])
    except ValueError:
        print("Both arguments must be numbers.")
        return
    print(a + b)

if __name__ == "__main__":
    main()
