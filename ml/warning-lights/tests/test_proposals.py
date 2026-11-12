import numpy as np

from wl.proposals import crop_windows, red_blobs, uncrop


def _panel(colour_bgr):
    img = np.full((400, 600, 3), 25, np.uint8)
    img[200:220, 300:320] = colour_bgr  # a 20 px lit lamp
    return img


def test_lit_red_lamp_found():
    bl = red_blobs(_panel((20, 20, 240)))
    assert any(b[0] <= 310 <= b[2] and b[1] <= 210 <= b[3] for b in bl)


def test_green_and_blue_lamps_ignored():
    assert red_blobs(_panel((40, 220, 40))) == [] and red_blobs(_panel((240, 120, 20))) == []


def test_dull_red_paint_ignored():
    img = np.full((400, 600, 3), (30, 30, 120), np.uint8)  # dim red surface, not brighter than surround
    assert red_blobs(img) == []


def test_window_is_k_times_blob_and_clipped():
    w = crop_windows([(300, 200, 320, 220)], 600, 400, k=4)
    assert w == [(270, 170, 350, 250)]
    assert crop_windows([(0, 0, 20, 20)], 600, 400, k=4)[0][:2] == (0, 0)


def test_nested_blob_of_similar_size_shares_window():
    assert len(crop_windows([(300, 200, 340, 240), (310, 210, 330, 230)], 600, 400)) == 1


def test_tiny_blob_inside_big_window_gets_its_own_zoom():
    assert len(crop_windows([(300, 200, 340, 240), (318, 218, 322, 222)], 600, 400)) == 2


def test_uncrop_maps_and_filters():
    preds = [{"image_id": 1, "category_id": 0, "bbox": [30, 30, 20, 20], "score": .9},
             {"image_id": 1, "category_id": 0, "bbox": [0, 0, 5, 5], "score": .9}]
    out = uncrop(preds, (270, 170, 350, 250), [(300, 200, 320, 220)])
    assert len(out) == 1 and out[0]["bbox"] == [300, 200, 20, 20]
