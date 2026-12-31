"""
Lab: Image Processing

An image is a dictionary with four keys:
    "mode"    always "greyscale" in this lab
    "height"  the number of rows
    "width"   the number of columns
    "pixels"  a list of brightness values in row-major order: the top row from
              left to right, then the next row, and so on

Brightness runs from 0 (black) to 255 (white).
"""
from labkit import load_image, print_values, save_image, show


# Part 1: Repair the inversion filter. This part has several bugs.


def get_pixel(image, row, col):
    """
    Return the brightness of the pixel at the given row and column.

    In Part 1, the place must be inside the image. In Part 2 you will change
    this function so that every place outside the image has brightness 0.
    """
    assert 0 <= row < image["height"]
    assert 0 <= col < image["width"]
    return image["pixels"][row * image["height"] + col]


def set_pixel(image, row, col, color):
    """
    Change the pixel at the given row and column to the given brightness. This
    changes the image itself. The place must be inside the image.
    """
    assert 0 <= row < image["height"]
    assert 0 <= col < image["width"]
    image["pixels"][col * image["width"] + row] = color


def inverted(image):
    """
    Return a new image with light and dark swapped: 0 becomes 255, 1 becomes
    254, and so on. The original image is not changed.
    """
    result = {
        "mode": "greyscale",
        "height": image["height"],
        "width": image["width"],
        "pixels": image["pixels"],
    }
    for row in range(image["height"] + 1):
        for col in range(image["width"] - 1):
            color = get_pixel(image, row, col)
            set_pixel(result, row, col, 254 - color)
    return result


# Part 2: Box blur


def blurred(image, blur_size):
    """
    Return a new image in which each pixel is the average of the square around
    it, rounded with round(). The original image is not changed.

    Parameters:
        * image (dict): a greyscale image
        * blur_size (int): the number of rows and columns in the square, a
          positive odd number

    Places outside the image count as 0. A large blur should not cost much
    more work than a small one.
    """
    raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # Try your filters here.
    lighthouse = load_image("images/lighthouse.png")
    show(lighthouse, "original")
    # show(inverted(lighthouse), "inverted")
