"""Tests for Image Processing, Continued. Run them all with: pytest test.py"""
import json
import random

from labkit import load_image
from labs import Failed, expect, steps, test

with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)

SHIFT = {(-5, 3): 0.5, (2, -7): 0.5}
KERNEL = {(-2, 1): 0.5, (0, 0): -1.25, (1, -2): 2, (3, 4): 0.25}


def picture(height, width, pixels, mode="greyscale"):
    return {"mode": mode, "height": height, "width": width, "pixels": list(pixels)}


def noise(height, width, seed=0, mode="greyscale"):
    rand = random.Random(seed)
    count = height * width
    if mode == "color":
        return picture(height, width, [tuple(rand.randint(0, 255) for _ in range(3)) for _ in range(count)], mode)
    return picture(height, width, [rand.randint(0, 255) for _ in range(count)])


SMALL = picture(2, 3, [30, 90, 60, 120, 210, 150])


def same_image(got, want, call, exact=True):
    """Compare images, and name the first pixel that differs."""
    if not isinstance(got, dict) or set(got) != {"mode", "height", "width", "pixels"}:
        raise Failed(f'{call} should return a dictionary with the keys "mode", "height", "width" and "pixels", but it returned {str(got)[:120]}')
    for key in ("mode", "height", "width"):
        expect(got[key], want[key], f'{call}["{key}"]')
    if not isinstance(got["pixels"], list):
        raise Failed(f'{call}["pixels"] should be a list, not a {type(got["pixels"]).__name__}.')
    if len(got["pixels"]) != len(want["pixels"]):
        raise Failed(f'{call} has {len(got["pixels"])} pixels, but it should have {len(want["pixels"])}.')
    pairs = enumerate(zip(got["pixels"], want["pixels"]))
    wrong = [i for i, (g, w) in pairs if (g != w if exact else abs(g - w) > 1e-6)]
    if wrong:
        row, col = divmod(wrong[0], want["width"])
        raise Failed(
            f"{call} has {len(wrong)} wrong pixels out of {len(want['pixels'])}.\n"
            f"The first is at row {row}, column {col}: it is {got['pixels'][wrong[0]]}, but it should be {want['pixels'][wrong[0]]}."
        )
    if exact:
        for i, value in enumerate(got["pixels"]):
            numbers = value if want["mode"] == "color" else (value,)
            if want["mode"] == "color" and not isinstance(value, tuple):
                raise Failed(f"{call} has {value!r} at position {i}. Each pixel of a color image must be a tuple.")
            if not all(isinstance(number, int) for number in numbers):
                raise Failed(f"{call} has {value!r} at position {i}. Pixels must be whole numbers, not floats.")


def unchanged(func, image, call):
    """Call func(image), and check that the image was left alone."""
    before = {**image, "pixels": image["pixels"][:]}
    result = func(image)
    if image != before:
        raise Failed(f"{call} changed the image it was given. It should build a new one instead.")
    if isinstance(result, dict) and result.get("pixels") is image["pixels"]:
        raise Failed(f"The result of {call} shares its pixel list with the original image. Changing one would change the other.")
    return result


def check_picture(func, name, expected, call, mode="greyscale"):
    got = unchanged(func, load_image(f"images/{name}.png", mode=mode), call)
    same_image(got, load_image(f"expected/{expected}.png", mode=mode), f"{call} on {name}.png")


def find(lab, name):
    """Return a function that the starter file does not have yet."""
    if not callable(getattr(lab, name, None)):
        raise Failed(f"There is no function named {name} in lab.py yet.")
    return getattr(lab, name)


# Part 1


@test("Part 1", "round_and_clip_image")
def _(lab):
    messy = picture(2, 4, [-3.2, 0.4, 0.6, 99.5, 100.5, 254.7, 255.5, 1000])
    got = unchanged(lab.round_and_clip_image, messy, "round_and_clip_image(image)")
    same_image(got, picture(2, 4, [0, 0, 1, 100, 100, 255, 255, 255]), "round_and_clip_image(a 2-by-4 image)")


@test("Part 1", "correlate with one weight")
def _(lab):
    same_image(lab.correlate(SMALL, {(0, 0): 1}), SMALL, "correlate(a 2-by-3 image, {(0, 0): 1})")
    same_image(lab.correlate(SMALL, {(0, 0): 3}), picture(2, 3, [90, 270, 180, 360, 630, 450]), "correlate(a 2-by-3 image, {(0, 0): 3})")
    same_image(lab.correlate(SMALL, {(0, -2): 1}), picture(2, 3, [0, 0, 30, 0, 0, 120]), "correlate(a 2-by-3 image, {(0, -2): 1})")
    same_image(lab.correlate(SMALL, {(-1, 0): 1}), picture(2, 3, [0, 0, 0, 30, 90, 60]), "correlate(a 2-by-3 image, {(-1, 0): 1})")


@test("Part 1", "correlate does not round, clip, or change the image")
def _(lab):
    call = "correlate(a 2-by-3 image, {(0, 0): 0.25, (1, 0): -1})"
    got = unchanged(lambda image: lab.correlate(image, {(0, 0): 0.25, (1, 0): -1}), SMALL, call)
    same_image(got, picture(2, 3, [-112.5, -187.5, -135, 30, 52.5, 37.5]), call, exact=False)


@test("Part 1", "correlate on random images")
def _(lab):
    for i in range(3):
        height, width, pixels, want = EXPECTED[f"zero {i}"]
        got = lab.correlate(picture(height, width, pixels), KERNEL)
        same_image(got, picture(height, width, want), f"correlate(a random {height}-by-{width} image, {KERNEL})", exact=False)


@test("Part 1", "correlate on the tiles picture")
def _(lab):
    check_picture(lambda image: lab.round_and_clip_image(lab.correlate(image, SHIFT)), "tiles", "tiles_zero", f"round_and_clip_image(correlate(image, {SHIFT}))")


# Part 2


@test("Part 2", "get_pixel_extend")
def _(lab):
    get = find(lab, "get_pixel_extend")
    for row, col, want in [(1, 1, 210), (1, 3, 150), (-2, -1, 30), (-5, 1, 90), (7, 0, 120), (9, 9, 150), (0, -3, 30), (1, 300, 150)]:
        expect(get(SMALL, row, col), want, f"get_pixel_extend(a 2-by-3 image, {row}, {col})")
    expect(get(picture(1, 2, [(9, 8, 7), (40, 50, 60)], "color"), 3, 5), (40, 50, 60), "get_pixel_extend(a 1-by-2 color image, 3, 5)")


@test("Part 2", "get_pixel_wrap")
def _(lab):
    get = find(lab, "get_pixel_wrap")
    for row, col, want in [(1, 1, 210), (1, -1, 150), (-1, 2, 150), (2, 4, 90), (0, 5, 60), (-3, -4, 150), (302, 201, 30)]:
        expect(get(SMALL, row, col), want, f"get_pixel_wrap(a 2-by-3 image, {row}, {col})")
    expect(get(picture(1, 2, [(9, 8, 7), (40, 50, 60)], "color"), 3, 6), (9, 8, 7), "get_pixel_wrap(a 1-by-2 color image, 3, 6)")


@test("Part 2", "correlate uses the function it is given")
def _(lab):
    for name in ("zero", "extend", "wrap"):
        extra = [] if name == "zero" else [find(lab, "get_pixel_" + name)]
        for i in range(3):
            height, width, pixels, want = EXPECTED[f"{name} {i}"]
            got = lab.correlate(picture(height, width, pixels), KERNEL, *extra)
            shown = ", get_pixel_" + name if extra else ""
            same_image(got, picture(height, width, want), f"correlate(a random {height}-by-{width} image, {KERNEL}{shown})", exact=False)
    got = lab.correlate(SMALL, {(5, 5): 2}, lambda image, row, col: 10 * row + col)
    same_image(got, picture(2, 3, [110, 112, 114, 130, 132, 134]), "correlate(a 2-by-3 image, {(5, 5): 2}, a function that returns 10 * row + col)")


@test("Part 2", "extend and wrap on the tiles picture")
def _(lab):
    for name in ("extend", "wrap"):
        get = find(lab, "get_pixel_" + name)
        check_picture(lambda image: lab.round_and_clip_image(lab.correlate(image, SHIFT, get)), "tiles", "tiles_" + name, f"correlate(image, {SHIFT}, get_pixel_{name})")


# Part 3


@test("Part 3", "blurred now extends the borders")
def _(lab):
    blurred = find(lab, "blurred")
    same_image(blurred(picture(2, 2, [90] * 4), 3), picture(2, 2, [90] * 4), "blurred(a 2-by-2 image of 90s, 3)")
    same_image(blurred(SMALL, 3), picture(2, 3, [83, 93, 103, 117, 127, 137]), "blurred(a 2-by-3 image, 3)")


@test("Part 3", "blurred on the lighthouse picture")
def _(lab):
    check_picture(lambda image: find(lab, "blurred")(image, 5), "lighthouse", "lighthouse_blurred_5", "blurred(image, 5)")


@test("Part 3", "sharpened on small images")
def _(lab):
    sharpened = find(lab, "sharpened")
    same_image(sharpened(SMALL, 1), SMALL, "sharpened(a 2-by-3 image, 1)")
    same_image(sharpened(SMALL, 3), picture(2, 3, [0, 87, 17, 123, 255, 163]), "sharpened(a 2-by-3 image, 3)")


@test("Part 3", "sharpened on pictures")
def _(lab):
    check_picture(lambda image: find(lab, "sharpened")(image, 7), "lighthouse", "lighthouse_sharpened_7", "sharpened(image, 7)")
    check_picture(lambda image: find(lab, "sharpened")(image, 3), "tiles", "tiles_sharpened_3", "sharpened(image, 3)")


@test("Part 3", "edges on small images")
def _(lab):
    edges = find(lab, "edges")
    same_image(edges(picture(3, 3, [70] * 9)), picture(3, 3, [0] * 9), "edges(a 3-by-3 image of 70s)")
    same_image(edges(picture(1, 4, [10, 10, 20, 20])), picture(1, 4, [0, 40, 40, 0]), "edges(a 1-by-4 image)")
    same_image(edges(picture(4, 1, [20, 20, 10, 10])), picture(4, 1, [0, 40, 40, 0]), "edges(a 4-by-1 image)")


@test("Part 3", "edges on pictures")
def _(lab):
    for name in ("lighthouse", "tiles"):
        check_picture(find(lab, "edges"), name, name + "_edges", "edges(image)")


# Part 4


@test("Part 4", "a color filter on small images")
def _(lab):
    double = lab.color_filter_from_greyscale_filter(lambda image: {**image, "pixels": [min(255, 2 * v) for v in image["pixels"]]})
    image = picture(1, 3, [(1, 2, 3), (40, 50, 60), (100, 150, 0)], "color")
    got = unchanged(double, image, "the color filter")
    same_image(got, picture(1, 3, [(2, 4, 6), (80, 100, 120), (200, 255, 0)], "color"), "a color filter that doubles every number, on a 1-by-3 image,")


@test("Part 4", "the filter receives proper greyscale images")
def _(lab):
    seen = []

    def spy(image):
        seen.append({**image, "pixels": image["pixels"][:]})
        return image

    lab.color_filter_from_greyscale_filter(spy)(picture(1, 2, [(1, 2, 3), (4, 5, 6)], "color"))
    expect(len(seen), 3, "The number of times that the greyscale filter was called")
    for pixels in ([1, 4], [2, 5], [3, 6]):
        if picture(1, 2, pixels) not in seen:
            raise Failed(f"The greyscale filter should have been called with {picture(1, 2, pixels)}, but it was called with these images:\n" + "\n".join(map(str, seen)))


@test("Part 4", "inverted and edges on the fruit picture")
def _(lab):
    for name in ("inverted", "edges"):
        check_picture(lab.color_filter_from_greyscale_filter(find(lab, name)), "fruit", "fruit_" + name, f"color_filter_from_greyscale_filter({name})", "color")


# Part 5


@test("Part 5", "make_blur_filter and make_sharpen_filter return filters")
def _(lab):
    for maker, plain in (("make_blur_filter", "blurred"), ("make_sharpen_filter", "sharpened")):
        make, func = find(lab, maker), find(lab, plain)
        three, five = make(3), make(5)
        image = noise(6, 7, 5)
        same_image(three(image), func(image, 3), f"{maker}(3)(a random image)")
        same_image(five(image), func(image, 5), f"{maker}(5)(a random image)")


@test("Part 5", "blurring and sharpening the fruit picture")
def _(lab):
    for maker, name in (("make_blur_filter", "blurred"), ("make_sharpen_filter", "sharpened")):
        filt = lab.color_filter_from_greyscale_filter(find(lab, maker)(5))
        check_picture(filt, "fruit", f"fruit_{name}_5", f"color_filter_from_greyscale_filter({maker}(5))", "color")


# Part 6


def adds(amount):
    return lambda image: {**image, "pixels": [v + amount for v in image["pixels"]]}


def times(amount):
    return lambda image: {**image, "pixels": [v * amount for v in image["pixels"]]}


@test("Part 6", "filter_cascade applies filters in order")
def _(lab):
    image = picture(1, 3, [1, 2, 3])
    same_image(lab.filter_cascade([adds(1), times(10)])(image), picture(1, 3, [20, 30, 40]), "filter_cascade([add 1, times 10])(an image)")
    same_image(lab.filter_cascade([times(10), adds(1)])(image), picture(1, 3, [11, 21, 31]), "filter_cascade([times 10, add 1])(an image)")
    same_image(lab.filter_cascade([adds(5)])(image), picture(1, 3, [6, 7, 8]), "filter_cascade([add 5])(an image)")
    same_image(lab.filter_cascade([])(image), image, "filter_cascade([])(an image)")


@test("Part 6", "a cascade of your own filters")
def _(lab):
    image, blur, edges = noise(6, 9, 11), find(lab, "make_blur_filter")(3), find(lab, "edges")
    want = lab.inverted(edges(blur(image)))
    same_image(lab.filter_cascade([blur, edges, lab.inverted])(image), want, "filter_cascade([a blur of size 3, edges, inverted])(a random image)")


@test("Part 6", "a cascade can be used more than once, and inside another")
def _(lab):
    image = picture(1, 3, [1, 2, 3])
    inner = lab.filter_cascade([adds(1), times(2)])
    for attempt in ("first", "second"):
        same_image(inner(image), picture(1, 3, [4, 6, 8]), f"The {attempt} use of filter_cascade([add 1, times 2])")
    same_image(lab.filter_cascade([inner, inner])(image), picture(1, 3, [10, 14, 18]), "A cascade of two cascades")


# Part 7. The first five tests are for the helper functions that the lab suggests.
# If you organize your code differently, they pass without checking anything.


STRIP = EXPECTED["strip"]


def helper(lab, name):
    return getattr(lab, name, None)


@test("Part 7", "helper: greyscale_image_from_color_image")
def _(lab):
    if func := helper(lab, "greyscale_image_from_color_image"):
        got = unchanged(func, load_image("images/strip.png", mode="color"), "greyscale_image_from_color_image")
        same_image(got, picture(4, 6, STRIP["grey"]), "greyscale_image_from_color_image(strip.png)")


@test("Part 7", "helper: compute_energy")
def _(lab):
    if func := helper(lab, "compute_energy"):
        same_image(func(picture(4, 6, STRIP["grey"])), picture(4, 6, STRIP["energy"]), "compute_energy(the greyscale strip)")


@test("Part 7", "helper: cumulative_energy_map")
def _(lab):
    if func := helper(lab, "cumulative_energy_map"):
        same_image(func(picture(4, 6, STRIP["energy"])), picture(4, 6, STRIP["cumulative"]), "cumulative_energy_map(the energy of the strip)", exact=False)


@test("Part 7", "helper: minimum_energy_seam")
def _(lab):
    if func := helper(lab, "minimum_energy_seam"):
        expect(func(picture(4, 6, STRIP["cumulative"])), set(STRIP["seam"]), "minimum_energy_seam(the cumulative map of the strip)")
        expect(func(picture(3, 4, [5] * 12)), {0, 4, 8}, "minimum_energy_seam(a 3-by-4 map of equal values), where ties go to the left,")


@test("Part 7", "helper: image_without_seam")
def _(lab):
    if func := helper(lab, "image_without_seam"):
        image = noise(3, 3, 1, "color")
        want = picture(3, 2, [image["pixels"][i] for i in (0, 2, 4, 5, 6, 8)], "color")
        same_image(func(image, {1, 3, 7}), want, "image_without_seam(a 3-by-3 image, {1, 3, 7})")


@test("Part 7", "seam_carving on small images")
def _(lab):
    image = picture(3, 4, [(9, 9, 9)] * 12, "color")
    same_image(lab.seam_carving(image, 1), picture(3, 3, [(9, 9, 9)] * 9, "color"), "seam_carving(a 3-by-4 image of one color, 1)")
    same_image(unchanged(lambda image: lab.seam_carving(image, 0), image, "seam_carving(image, 0)"), image, "seam_carving(a 3-by-4 image, 0)")
    strip = load_image("images/strip.png", mode="color")
    want = picture(4, 5, [p for i, p in enumerate(strip["pixels"]) if i not in STRIP["seam"]], "color")
    same_image(unchanged(lambda image: lab.seam_carving(image, 1), strip, "seam_carving(image, 1)"), want, "seam_carving(strip.png, 1)")


@test("Part 7", "seam_carving removes 1 column from the fruit picture")
def _(lab):
    check_carving(lab, 1)


@test("Part 7", "seam_carving removes 12 columns from the fruit picture")
def _(lab):
    check_carving(lab, 12)


def check_carving(lab, count):
    fruit = load_image("images/fruit.png", mode="color")
    got = unchanged(lambda image: lab.seam_carving(image, count), fruit, f"seam_carving(image, {count})")
    same_image(got, load_image(f"expected/fruit_carved_{count}.png", mode="color"), f"seam_carving(fruit.png, {count})")


@test("Part 7", "seam_carving keeps up with tall images", speed=True)
def _(lab):
    short, tall = (steps(lambda: lab.seam_carving(noise(height, 5, 2, "color"), 1), 5_000_000) for height in (15, 60))
    if tall > 8 * short:
        raise Failed(
            f"seam_carving works, but it is too slow for tall images.\nAn image with 15 rows took {short:,} steps, and one with 60 rows took {tall:,}. "
            f"That is {tall / short:.0f} times the work for 4 times the pixels. Look for work that is repeated for every path, or a search through a list for every pixel."
        )
