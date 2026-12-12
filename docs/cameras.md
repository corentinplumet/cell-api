# The cameras

Each camera of the cell has a name: `cam1`, `cam2`, ... The cell doesn't list them: the organisers tell you which
cameras your cell has and where they are. `check_cell.py` checks each one
([step 3](get-started/talk-to-the-cell.md#check-every-part-of-your-cell)).

## One image, as a JPEG

```python
jpeg = cell.image("cam1")          # bytes: a JPEG file
with open("cam1.jpg", "wb") as f:
    f.write(jpeg)
```

`image()` returns the camera's **latest** frame. Call it again for a new one.

## One image, as an array

For your own image processing or a model, `image_array()` gives the same frame as a NumPy array, decoded by OpenCV:

```python
import cv2

img = cell.image_array("cam1")     # shape (height, width, 3), uint8, BGR
cv2.imshow("cam1", img)
cv2.waitKey(0)

rgb = img[:, :, ::-1]              # most models want RGB: reverse the channels
```

The colour order is **BGR**, OpenCV's. `image_array()` needs NumPy and OpenCV: the full install of
[step 2](get-started/install.md#install) has them.

## The image's size

- **Until the cell records** a demonstration, images come at the camera's full sensor size.
- **Once the cell has recorded**, the cameras stay in their dataset mode, and `image()` gives the camera's frame in
  that mode. It isn't always the recorded size: on some cameras that mode is 1024 × 768 for 640 × 480 recordings,
  and the recording cuts each frame to the dataset's shape and shrinks it.

Check the size you get with `img.shape` rather than assuming one. To give a policy the same frames as its training
data: [`as_recorded()`](policy.md#the-same-frames-as-your-training-data).

## Calibration

Where each camera is, and its lens's parameters, come from its calibration: [Calibrating a camera](calibration.md).
