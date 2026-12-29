"""
Lab: Image Processing, Continued

A greyscale image is a dictionary with the keys "mode", "height", "width" and
"pixels", as in the first lab. In a color image, "mode" is "color", and each
pixel is a tuple (red, green, blue) of three whole numbers from 0 to 255.
"""
from labkit import load_image, print_values, save_image, show


# >>> Your code from the first lab goes here, in place of this line.


# Part 1: Correlation


def correlate(image, kernel):
    """
    Return a new image, the result of correlating the image with the kernel.
    The original image is not changed.

    The results are not rounded or clipped, so they may be negative, larger
    than 255, or not whole numbers.

    Parameters:
        * image (dict): a greyscale image
        * kernel (dict): maps (row, col) offsets to numbers. The offset (0, 0)
          is the center of the kernel, and offsets that are missing count as 0.
    """
    raise NotImplementedError


def round_and_clip_image(image):
    """
    Return a new greyscale image in which every value has been turned into a
    whole number with round(), and then moved into the range 0 to 255:
    negative values become 0, and values above 255 become 255.
    The original image is not changed.
    """
    raise NotImplementedError


# Part 2: Edge behaviors. Write get_pixel_extend and get_pixel_wrap here.


# Part 3: Filters. Change blurred, and write sharpened and edges here.


# Part 4: Color


def color_filter_from_greyscale_filter(filt):
    """
    Given a filter (a function that takes a greyscale image and returns a
    greyscale image), return a function that takes a color image and returns a
    new color image: the filter is applied to the red, green and blue parts
    separately. The color image that is passed in is not changed.
    """
    raise NotImplementedError


# Part 5: Making filters. Write make_blur_filter and make_sharpen_filter here.


# Part 6: Cascades


def filter_cascade(filters):
    """
    Given a list of filters (functions that take an image and return an image),
    return a new filter that applies all of them, one after another, in order.
    """
    raise NotImplementedError


# Part 7: Seam carving


def seam_carving(color_image, num_cols):
    """
    Return a new color image with num_cols fewer columns, made by removing the
    seam with the lowest energy, num_cols times. The original image is not
    changed.
    """
    raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # Try your filters here.
    fruit = load_image("images/fruit.png", mode="color")
    show(fruit, "original")
