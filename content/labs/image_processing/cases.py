"""Tests for the Image Processing lab. Run them all with: pytest test.py"""
import json
import random

from labkit import load_image
from labs import Failed, expect, steps, test

with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)


def picture(height, width, pixels):
    return {"mode": "greyscale", "height": height, "width": width, "pixels": list(pixels)}


def noise(height, width, seed=0):
    rand = random.Random(seed)
    return picture(height, width, [rand.randint(0, 255) for _ in range(height * width)])


SMALL = picture(2, 3, [0, 50, 100, 150, 200, 250])
TALL = picture(4, 2, [10, 20, 30, 40, 50, 60, 70, 80])
DOT = picture(5, 5, [0] * 12 + [225] + [0] * 12)


def same_image(got, want, call):
    """Compare images, and name the first pixel that differs."""
    if not isinstance(got, dict) or set(got) != {"mode", "height", "width", "pixels"}:
        raise Failed(f'{call} should return a dictionary with the keys "mode", "height", "width" and "pixels", but it returned {str(got)[:120]}')
    for key in ("mode", "height", "width"):
        expect(got[key], want[key], f'{call}["{key}"]')
    if not isinstance(got["pixels"], list):
        raise Failed(f'{call}["pixels"] should be a list, not a {type(got["pixels"]).__name__}.')
    if len(got["pixels"]) != len(want["pixels"]):
        raise Failed(f'{call} has {len(got["pixels"])} pixels, but it should have {len(want["pixels"])}.')
    wrong = [i for i, (g, w) in enumerate(zip(got["pixels"], want["pixels"])) if g != w]
    if wrong:
        row, col = divmod(wrong[0], want["width"])
        raise Failed(
            f"{call} has {len(wrong)} wrong pixels out of {len(want['pixels'])}.\n"
            f"The first is at row {row}, column {col}: it is {got['pixels'][wrong[0]]}, but it should be {want['pixels'][wrong[0]]}."
        )
    for i, value in enumerate(got["pixels"]):
        if not isinstance(value, int):
            raise Failed(f"{call} has {value!r} at position {i}. Pixels must be whole numbers, not floats.")


def unchanged(func, image, call):
    """Call func(image), and check that the image was left alone."""
    before = picture(image["height"], image["width"], image["pixels"])
    result = func(image)
    if image != before:
        raise Failed(f"{call} changed the image it was given. It should build a new one instead.")
    if isinstance(result, dict) and result.get("pixels") is image["pixels"]:
        raise Failed(f"The result of {call} shares its pixel list with the original image. Changing one would change the other.")
    return result


def saved(name):
    return picture(*EXPECTED[name])


@test("Part 1", "get_pixel inside the image")
def _(lab):
    for row, col, want in [(0, 0, 0), (0, 2, 100), (1, 0, 150), (1, 2, 250)]:
        expect(lab.get_pixel(SMALL, row, col), want, f"get_pixel(a 2-by-3 image, {row}, {col})")
    expect(lab.get_pixel(TALL, 3, 1), 80, "get_pixel(a 4-by-2 image, 3, 1)")


@test("Part 1", "set_pixel changes one pixel")
def _(lab):
    for row, col in [(0, 1), (3, 0), (2, 1)]:
        image = picture(4, 2, TALL["pixels"])
        want = picture(4, 2, TALL["pixels"])
        want["pixels"][row * 2 + col] = 5
        lab.set_pixel(image, row, col, 5)
        same_image(image, want, f"After set_pixel(a 4-by-2 image, {row}, {col}, 5), the image")


@test("Part 1", "set_pixel refuses places outside the image")
def _(lab):
    for row, col in [(-1, 0), (4, 0), (0, -1), (0, 2)]:
        try:
            lab.set_pixel(picture(4, 2, TALL["pixels"]), row, col, 5)
        except AssertionError:
            continue
        raise Failed(f"set_pixel(a 4-by-2 image, {row}, {col}, 5) should raise an AssertionError, because that place is outside the image.")


@test("Part 1", "inverted on small images")
def _(lab):
    same_image(lab.inverted(picture(2, 3, SMALL["pixels"])), picture(2, 3, [255, 205, 155, 105, 55, 5]), "inverted(a 2-by-3 image)")
    same_image(lab.inverted(picture(1, 4, [7, 90, 128, 243])), picture(1, 4, [248, 165, 127, 12]), "inverted(a 1-by-4 image)")
    same_image(lab.inverted(lab.inverted(noise(6, 9, 3))), noise(6, 9, 3), "inverted(inverted(image))")


@test("Part 1", "inverted leaves the original alone")
def _(lab):
    unchanged(lab.inverted, picture(2, 3, SMALL["pixels"]), "inverted")


def check_picture(lab, name, func, expected, call):
    got = unchanged(func, load_image(f"images/{name}.png"), call)
    same_image(got, load_image(f"expected/{expected}.png"), f"{call} on {name}.png")


@test("Part 1", "inverted on the lighthouse picture")
def _(lab):
    check_picture(lab, "lighthouse", lab.inverted, "lighthouse_inverted", "inverted")


@test("Part 1", "inverted on the skyline picture")
def _(lab):
    check_picture(lab, "skyline", lab.inverted, "skyline_inverted", "inverted")


@test("Part 1", "inverted on the tiles picture")
def _(lab):
    check_picture(lab, "tiles", lab.inverted, "tiles_inverted", "inverted")


@test("Part 2", "get_pixel returns 0 outside the image")
def _(lab):
    for row, col in [(-1, 0), (0, -1), (2, 0), (0, 3), (-7, -7), (50, 1), (1, 50)]:
        expect(lab.get_pixel(SMALL, row, col), 0, f"get_pixel(a 2-by-3 image, {row}, {col}), which is outside the image,")
    expect(lab.get_pixel(SMALL, 1, 1), 200, "get_pixel(a 2-by-3 image, 1, 1)")


@test("Part 2", "blurred on small images")
def _(lab):
    want = [25 if 1 <= r <= 3 and 1 <= c <= 3 else 0 for r in range(5) for c in range(5)]
    same_image(lab.blurred(DOT, 3), picture(5, 5, want), "blurred(one bright dot, 3)")
    same_image(lab.blurred(SMALL, 1), SMALL, "blurred(a 2-by-3 image, 1)")
    same_image(lab.blurred(picture(3, 4, [0] * 12), 5), picture(3, 4, [0] * 12), "blurred(a black image, 5)")


@test("Part 2", "blurred on a single bright pixel")
def _(lab):
    dot = load_image("images/dot.png")
    for size in (1, 3, 5, 7):
        reach = size // 2
        value = round(255 / size**2)
        want = [value if abs(r - 5) <= reach and abs(c - 5) <= reach else 0 for r in range(11) for c in range(11)]
        same_image(lab.blurred(dot, size), picture(11, 11, want), f"blurred(dot.png, {size})")


@test("Part 2", "blurred at the borders")
def _(lab):
    same_image(lab.blurred(picture(2, 2, [90, 90, 90, 90]), 3), picture(2, 2, [40] * 4), "blurred(a 2-by-2 image of 90s, 3)")
    same_image(lab.blurred(picture(1, 1, [250]), 5), picture(1, 1, [10]), "blurred(a single pixel of 250, 5)")


@test("Part 2", "blurred on random images")
def _(lab):
    for n, (height, width) in enumerate([(1, 1), (1, 6), (7, 1), (5, 8), (9, 6)]):
        for size in (3, 7):
            call = f"blurred(a random {height}-by-{width} image, {size})"
            got = unchanged(lambda image: lab.blurred(image, size), noise(height, width, n), "blurred")
            same_image(got, picture(*EXPECTED[f"blur {size} {n}"]), call)


@test("Part 2", "blurred on the lighthouse picture, size 3")
def _(lab):
    check_picture(lab, "lighthouse", lambda image: lab.blurred(image, 3), "lighthouse_blurred_3", "blurred(image, 3)")


@test("Part 2", "blurred on the lighthouse picture, size 9")
def _(lab):
    check_picture(lab, "lighthouse", lambda image: lab.blurred(image, 9), "lighthouse_blurred_9", "blurred(image, 9)")


@test("Part 2", "blurred on the skyline picture, size 3")
def _(lab):
    check_picture(lab, "skyline", lambda image: lab.blurred(image, 3), "skyline_blurred_3", "blurred(image, 3)")


@test("Part 2", "blurred on the skyline picture, size 9")
def _(lab):
    check_picture(lab, "skyline", lambda image: lab.blurred(image, 9), "skyline_blurred_9", "blurred(image, 9)")


@test("Part 2", "blurred on the tiles picture, size 3")
def _(lab):
    check_picture(lab, "tiles", lambda image: lab.blurred(image, 3), "tiles_blurred_3", "blurred(image, 3)")


@test("Part 2", "blurred on the tiles picture, size 9")
def _(lab):
    check_picture(lab, "tiles", lambda image: lab.blurred(image, 9), "tiles_blurred_9", "blurred(image, 9)")


@test("Part 2", "a large blur costs about as much as a small one", speed=True)
def _(lab):
    small, large = (steps(lambda: lab.blurred(noise(n, n), 3)) for n in (16, 32))
    if large > 6 * small:
        raise Failed(
            f"blurred works, but it is too slow.\nA 16-by-16 image took {small:,} steps and a 32-by-32 image took {large:,}. "
            f"That is {large / small:.0f} times the work for 4 times the pixels. Look for a step that copies or searches a whole list for every pixel."
        )
    narrow, wide = (steps(lambda: lab.blurred(noise(40, 40), size)) for size in (3, 21))
    if wide > 4 * narrow:
        raise Failed(
            f"blurred works, but it is too slow for large sizes.\nOn a 40-by-40 image, size 3 took {narrow:,} steps and size 21 took {wide:,}. "
            "Adding up every square from scratch repeats most of the work. See section 4.4 of the lab."
        )

