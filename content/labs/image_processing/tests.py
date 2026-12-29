"""Tests for the Image Processing lab. Run them all with: python3 tests.py"""
import json
import random

from labkit import load_gray
from labs import Failed, expect, steps, test

with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)


def picture(height, width, pixels):
    return {"height": height, "width": width, "pixels": list(pixels)}


def noise(height, width, seed=0):
    rand = random.Random(seed)
    return picture(height, width, [rand.randint(0, 255) for _ in range(height * width)])


SMALL = picture(2, 3, [0, 50, 100, 150, 200, 250])
TALL = picture(4, 2, [10, 20, 30, 40, 50, 60, 70, 80])
DOT = picture(5, 5, [0] * 12 + [225] + [0] * 12)


def same_image(got, want, call, slack=0):
    """Compare images, and name the first pixel that differs."""
    if not isinstance(got, dict) or set(got) != {"height", "width", "pixels"}:
        raise Failed(f'{call} should return a dictionary with the keys "height", "width" and "pixels", but it returned {str(got)[:120]}')
    for key in ("height", "width"):
        expect(got[key], want[key], f'{call}["{key}"]')
    if not isinstance(got["pixels"], list):
        raise Failed(f'{call}["pixels"] should be a list, not a {type(got["pixels"]).__name__}.')
    if len(got["pixels"]) != len(want["pixels"]):
        raise Failed(f'{call} has {len(got["pixels"])} pixels, but it should have {len(want["pixels"])}.')
    wrong = [i for i, (g, w) in enumerate(zip(got["pixels"], want["pixels"])) if abs(g - w) > slack]
    if wrong:
        row, col = divmod(wrong[0], want["width"])
        raise Failed(
            f"{call} has {len(wrong)} wrong pixels out of {len(want['pixels'])}.\n"
            f"The first is at row {row}, column {col}: it is {got['pixels'][wrong[0]]}, but it should be {want['pixels'][wrong[0]]}."
        )
    if not slack:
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


def check_filter(func, name, call):
    """Compare with stored results for small random images."""
    for n, (height, width) in enumerate([(1, 1), (1, 6), (7, 1), (5, 8), (9, 6)]):
        got = unchanged(func, noise(height, width, n), call)
        same_image(got, saved(f"{name} {n}"), f"{call} on a random {height}-by-{width} image")


def grows_with_pixels(func, call):
    """Four times the pixels should take about four times the work."""
    small, large = (steps(lambda: func(noise(n, n))) for n in (16, 32))
    if large > 6 * small:
        raise Failed(
            f"{call} gives an answer, but it is too slow.\nA 16-by-16 image took {small:,} steps and a 32-by-32 image took {large:,}. "
            f"That is {large / small:.0f} times the work for 4 times the pixels. Look for a step that copies or searches a whole list for every pixel."
        )


@test("Part 1", "index_of uses row-major order")
def _(lab):
    expect(lab.index_of(SMALL, 0, 2), 2, "index_of(a 2-by-3 image, 0, 2)")
    expect(lab.index_of(SMALL, 1, 0), 3, "index_of(a 2-by-3 image, 1, 0)")
    expect(lab.index_of(TALL, 3, 1), 7, "index_of(a 4-by-2 image, 3, 1)")


@test("Part 1", "map_pixels reaches every pixel")
def _(lab):
    got = lab.map_pixels(picture(2, 3, SMALL["pixels"]), lambda v: v + 1)
    same_image(got, picture(2, 3, [1, 51, 101, 151, 201, 251]), "map_pixels(a 2-by-3 image, add one)")


@test("Part 1", "map_pixels leaves the original alone")
def _(lab):
    unchanged(lambda image: lab.map_pixels(image, lambda v: 7), picture(4, 2, TALL["pixels"]), "map_pixels")


@test("Part 1", "negative of small images")
def _(lab):
    same_image(lab.negative(picture(2, 3, SMALL["pixels"])), picture(2, 3, [255, 205, 155, 105, 55, 5]), "negative(a 2-by-3 image)")
    image = noise(6, 9, 3)
    same_image(lab.negative(lab.negative(image)), noise(6, 9, 3), "negative(negative(image))")


@test("Part 1", "negative of the lighthouse")
def _(lab):
    same_image(lab.negative(load_gray("images/lighthouse.png")), load_gray("expected/negative.png"), "negative(lighthouse)")


@test("Part 2", "mirror of small images")
def _(lab):
    same_image(unchanged(lab.mirror, picture(2, 3, SMALL["pixels"]), "mirror"), picture(2, 3, [100, 50, 0, 250, 200, 150]), "mirror(a 2-by-3 image)")
    same_image(lab.mirror(picture(4, 2, TALL["pixels"])), picture(4, 2, [20, 10, 40, 30, 60, 50, 80, 70]), "mirror(a 4-by-2 image)")
    same_image(lab.mirror(lab.mirror(noise(5, 7))), noise(5, 7), "mirror(mirror(image))")


@test("Part 3", "nearest_pixel inside and outside")
def _(lab):
    for row, col, want in [(0, 1, 50), (1, 2, 250), (-1, 1, 50), (-9, -9, 0), (5, 5, 250), (1, -2, 150), (0, 3, 100)]:
        expect(lab.nearest_pixel(SMALL, row, col), want, f"nearest_pixel(a 2-by-3 image, {row}, {col})")


@test("Part 3", "apply_kernel with an identity kernel")
def _(lab):
    kernel = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
    got = unchanged(lambda image: lab.apply_kernel(image, kernel), noise(4, 6), "apply_kernel")
    same_image(got, noise(4, 6), "apply_kernel(image, identity)", 1e-9)
    expect(kernel, [[0, 0, 0], [0, 1, 0], [0, 0, 0]], "After apply_kernel, the kernel")


@test("Part 3", "apply_kernel does not flip the kernel")
def _(lab):
    kernel = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    want = [0] * 25
    for r in range(3):
        for c in range(3):
            want[(r + 1) * 5 + c + 1] = 225 * kernel[2 - r][2 - c]
    same_image(lab.apply_kernel(DOT, kernel), picture(5, 5, want), "apply_kernel(one white dot, [[1, 2, 3], [4, 5, 6], [7, 8, 9]])", 1e-9)


@test("Part 3", "apply_kernel at the borders")
def _(lab):
    got = lab.apply_kernel(SMALL, [[0, 0, 0], [0, 0, 1], [0, 0, 0]])
    same_image(got, picture(2, 3, [50, 100, 100, 200, 250, 250]), "apply_kernel(a 2-by-3 image, look one to the right)", 1e-9)
    got = lab.apply_kernel(SMALL, [[0.5] + [0] * 4] + [[0] * 5 for _ in range(4)])
    same_image(got, picture(2, 3, [0, 0, 0, 0, 0, 0]), "apply_kernel(a 2-by-3 image, a 5-by-5 kernel with only the top left set)", 1e-9)


@test("Part 3", "apply_kernel keeps values that do not fit a picture")
def _(lab):
    got = lab.apply_kernel(SMALL, [[-1.5]])
    same_image(got, picture(2, 3, [0, -75, -150, -225, -300, -375]), "apply_kernel(a 2-by-3 image, [[-1.5]])", 1e-9)


@test("Part 3", "tidy rounds and limits")
def _(lab):
    got = unchanged(lab.tidy, picture(2, 3, [-4.2, 0.6, 254.7, 255.4, 900, 31]), "tidy")
    same_image(got, picture(2, 3, [0, 1, 255, 255, 255, 31]), "tidy(pixels -4.2, 0.6, 254.7, 255.4, 900, 31)")


@test("Part 3", "apply_kernel does not waste work", speed=True)
def _(lab):
    grows_with_pixels(lambda image: lab.apply_kernel(image, [[1, 1, 1]] * 3), "apply_kernel")


@test("Part 4", "running_totals of small images")
def _(lab):
    want = [[0, 0, 0, 0], [0, 0, 50, 150], [0, 150, 400, 750]]
    expect(lab.running_totals(SMALL), want, "running_totals(a 2-by-3 image)")
    expect(lab.running_totals(TALL), [[0, 0, 0], [0, 10, 30], [0, 40, 100], [0, 90, 210], [0, 160, 360]], "running_totals(a 4-by-2 image)")


@test("Part 4", "running_totals is fast", speed=True)
def _(lab):
    grows_with_pixels(lab.running_totals, "running_totals")


@test("Part 4", "local_averages is exact")
def _(lab):
    got = unchanged(lambda image: lab.local_averages(image, 3), picture(2, 3, SMALL["pixels"]), "local_averages")
    want = [v / 9 for v in (600, 900, 1200, 1050, 1350, 1650)]
    same_image(got, picture(2, 3, want), "local_averages(a 2-by-3 image, 3)", 1e-6)
    same_image(lab.local_averages(SMALL, 1), SMALL, "local_averages(a 2-by-3 image, 1)", 1e-6)


@test("Part 4", "blur of small images")
def _(lab):
    want = [25 if 1 <= r <= 3 and 1 <= c <= 3 else 0 for r in range(5) for c in range(5)]
    same_image(lab.blur(DOT, 3), picture(5, 5, want), "blur(one white dot, 3)")
    check_filter(lambda image: lab.blur(image, 3), "blur 3", "blur with size 3")
    check_filter(lambda image: lab.blur(image, 7), "blur 7", "blur with size 7")


@test("Part 4", "blur of the lighthouse")
def _(lab):
    same_image(lab.blur(load_gray("images/lighthouse.png"), 9), load_gray("expected/blur_9.png"), "blur(lighthouse, 9)")


@test("Part 4", "a wide blur costs about as much as a narrow one", speed=True)
def _(lab):
    grows_with_pixels(lambda image: lab.blur(image, 3), "blur")
    narrow, wide = (steps(lambda: lab.blur(noise(40, 40), size)) for size in (3, 21))
    if wide > 4 * narrow:
        raise Failed(
            f"blur gives an answer, but it is too slow for large sizes.\nOn a 40-by-40 image, size 3 took {narrow:,} steps and size 21 took {wide:,}. "
            "Adding up every square from scratch repeats most of the work. Use running_totals."
        )


@test("Part 5", "sharpen of small images")
def _(lab):
    check_filter(lambda image: lab.sharpen(image, 3), "sharpen 3", "sharpen with size 3")
    check_filter(lambda image: lab.sharpen(image, 5), "sharpen 5", "sharpen with size 5")


@test("Part 5", "sharpen of the lighthouse")
def _(lab):
    same_image(lab.sharpen(load_gray("images/lighthouse.png"), 9), load_gray("expected/sharpen_9.png"), "sharpen(lighthouse, 9)")


@test("Part 5", "sharpen is fast", speed=True)
def _(lab):
    narrow, wide = (steps(lambda: lab.sharpen(noise(40, 40), size)) for size in (3, 21))
    if wide > 4 * narrow:
        raise Failed(f"sharpen gives an answer, but it is too slow.\nSize 3 took {narrow:,} steps and size 21 took {wide:,}.")


@test("Part 6", "edges of small images")
def _(lab):
    same_image(lab.edges(picture(3, 3, [80] * 9)), picture(3, 3, [0] * 9), "edges(a flat gray image)")
    same_image(lab.edges(picture(3, 4, [0, 0, 30, 30] * 3)), picture(3, 4, [0, 120, 120, 0] * 3), "edges(an image with one vertical edge)")
    check_filter(lab.edges, "edges", "edges")


@test("Part 6", "edges of the lighthouse")
def _(lab):
    same_image(lab.edges(load_gray("images/lighthouse.png")), load_gray("expected/edges.png"), "edges(lighthouse)")


if __name__ == "__main__":
    import labs

    labs.main()
