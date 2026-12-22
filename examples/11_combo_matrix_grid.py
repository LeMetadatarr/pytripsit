"""Build the combo matrix and render it as a status lookup table by category pair.

    python examples/11_combo_matrix_grid.py
"""
import pytripsit

pytripsit.set_delay(3.0)

matrix = pytripsit.category_matrix()
table = {(i.category_a, i.category_b): i for i in matrix}

cats = sorted(pytripsit.CATEGORY_EXEMPLARS)
print("rows x cols = TripSit risk status (using category exemplars)\n")
for cat_a in cats:
    for cat_b in cats:
        key = (cat_a, cat_b) if (cat_a, cat_b) in table else (cat_b, cat_a)
        inter = table.get(key)
        status = inter.status if inter and inter.found else "no rating"
        print(f"  {cat_a:>16} x {cat_b:<16} {status}")
