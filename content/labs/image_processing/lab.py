"""
Lab: Image Processing

An image is a dictionary with three keys:
    "height"  the number of rows
    "width"   the number of columns
    "pixels"  a list of brightness values in row-major order: the top row from
              left to right, then the next row, and so on

Brightness runs from 0 (black) to 255 (white).
"""
import math

from labkit import load_gray, save, show


# Part 1: Repair the negative. The code in this part has four bugs.


def index_of(image, row, col):
    """Return the position of the pixel at (row, col) in image["pixels"]."""
    return row * image["height"] + col


def pixel_at(image, row, col):
    """Return the brightness at (row, col), which must be inside the image."""
    return image["pixels"][index_of(image, row, col)]


def map_pixels(image, func):
    """
    Return a new image in which every brightness v is replaced by func(v).
    The original image is not changed.
    """
    result = {
        "height": image["height"],
        "width": image["width"],
        "pixels": image["pixels"],
    }
    for row in range(image["height"]):
        for col in range(image["width"] - 1):
            value = pixel_at(image, row, col)
            result["pixels"][index_of(image, row, col)] = func(value)
    return result


def negative(image):
    """Return a new image with dark and light swapped: 0 becomes 255."""
    return map_pixels(image, lambda value: 256 - value)


# Part 2: Mirror


def mirror(image):
    """Return a new image that is flipped left to right."""
    raise NotImplementedError


# Part 3: Kernels


def nearest_pixel(image, row, col):
    """
    Return the brightness at (row, col). If that place is outside the image,
    return the brightness of the closest pixel that is inside.
    """
    raise NotImplementedError


def apply_kernel(image, kernel):
    """
    Return a new image in which each pixel is the weighted sum of the pixels
    around it.

    Parameters:
        * image (dict): the image to filter
        * kernel (list): a square list of rows of numbers, with an odd size.
          Its middle entry is the weight of the pixel being computed.

    The results are not rounded or limited to 0 through 255, so the output may
    not be a picture that can be saved.
    """
    raise NotImplementedError


def tidy(image):
    """
    Return a new image that can be saved: each value is rounded to the nearest
    whole number, and then limited to the range 0 through 255.
    """
    raise NotImplementedError


# Part 4: Blur, at any size


def running_totals(image):
    """
    Return a list of height + 1 rows, each with width + 1 numbers. The entry
    at [r][c] is the sum of all pixels above row r and left of column c.
    """
    raise NotImplementedError


def local_averages(image, size):
    """
    Return a new image in which each pixel is the exact average of the
    size-by-size square around it. The size is odd. Results are not rounded.

    The work must not depend much on the size: a 21-by-21 blur should cost
    about as much as a 3-by-3 blur.
    """
    raise NotImplementedError


def blur(image, size):
    """Return a new image, ready to save, blurred with a size-by-size square."""
    raise NotImplementedError


# Part 5: Sharpen


def sharpen(image, size):
    """
    Return a new image, ready to save, in which each pixel is twice the
    original minus the exact average of the size-by-size square around it.
    """
    raise NotImplementedError


# Part 6: Edges


def edges(image):
    """
    Return a new image, ready to save, that is bright where the original
    changes quickly and dark where it is flat.
    """
    raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # Try your filters here.
    lighthouse = load_gray("images/lighthouse.png")
    show(lighthouse, "original")
    # show(negative(lighthouse), "negative")
