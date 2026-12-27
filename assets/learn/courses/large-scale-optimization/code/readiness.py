"""Large-Scale Optimization for Energy Systems, Readiness check

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/readiness.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run its test
import numpy as np


def model(x, a, B):
    """Largest of several affine functions at the point x.

    a holds one intercept for each function, B one row of slopes."""
    # Compute the value of every function. Return the largest.
    return 0.0


# The test. You do not need to change anything below this line.
two = np.array([2, 4]), np.array([[3, 2], [1, 1]])  # a and B
three = np.array([60, 30, 10]), np.array([[-4, -2], [1, 1], [3, 2]])
tests = [(two, [0, 0], 4, "The two functions have the values 2 and 4 there."),
         (two, [2, 3], 14, "The two functions have the values 14 and 9 there."),
         (two, [-3, -3], -2, "Both values are negative. Do not start at 0."),
         (three, [10, 10], 60, "The functions have the values 0, 50 and 60.")]
slips = {1: "It returns the position of the largest value, not the value.",
         10: "B * x works entry by entry. B @ x gives one sum for each row.",
         11: "The slopes of a function are a row of B, not a column.",
         16: "Add each intercept to its own term, then take the maximum."}
for (a, B), point, value, hint in tests:
    answer = model(np.array(point), a, B)
    if np.array_equal(answer, value):
        continue
    if answer is None:
        hint = "It returns nothing. Its last line has to be a return."
    elif np.ndim(answer) > 0:
        hint = "It returns all values. Return only the largest."
    else:
        hint = slips.get(float(answer), hint)
    print(f"At x = {point} it returns {answer}, it should be {value}.")
    print(hint)
    break
else:  # no break: every test was passed
    largest = model(np.array([5, 4]), *three)
    print("The function is right.")
    print(f"For the three functions it returns {largest:g} at x = [5, 4].")
