"""Build the TripSit category-by-category combo matrix and print it as a grid.

This issues O(n^2/2) live requests; keep the transport delay generous.

    python examples/04_category_matrix.py
"""
import pytripsit

# Be courteous: combo crawls hammer the rate limiter otherwise.
pytripsit.set_delay(3.0)

matrix = pytripsit.category_matrix(include_self=False)

print(f"{len(matrix)} category pairs\n")
for inter in matrix:
    print(f"  {inter.category_a:>16} x {inter.category_b:<16} -> {inter.status or 'no rating'}")
