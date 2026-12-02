/** Convert a PARTS artwork result to a transparent PNG Blob in a browser window. */
export async function artworkToPng(artwork, viewport) {
  if (artwork?.artwork_version !== 1 || artwork.media_type !== "image/svg+xml"
    || typeof artwork.svg !== "string" || !Number.isFinite(artwork.width)
    || !Number.isFinite(artwork.height) || artwork.width <= 0 || artwork.height <= 0) {
    throw artworkError("E_ARTWORK_CONFIG", "Expected PARTS artwork version 1");
  }
  const { width, height } = viewport ?? {};
  if (![width, height].every(value => Number.isInteger(value) && value >= 1 && value <= 4096)) {
    throw artworkError("E_ARTWORK_VIEWPORT", "PNG width and height must be integers from 1 to 4096");
  }
  try {
    const image = new Image();
    image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(artwork.svg);
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    if (!context) {
      throw artworkError("E_ARTWORK_PNG", "Canvas 2D is unavailable");
    }
    const scale = Math.min(width / artwork.width, height / artwork.height);
    const drawWidth = artwork.width * scale;
    const drawHeight = artwork.height * scale;
    context.drawImage(image, (width - drawWidth) / 2, (height - drawHeight) / 2,
      drawWidth, drawHeight);
    return await new Promise((resolve, reject) => {
      canvas.toBlob(blob => {
        if (blob) {
          resolve(blob);
        } else {
          reject(artworkError("E_ARTWORK_PNG", "Canvas could not encode PNG"));
        }
      }, "image/png");
    });
  } catch (error) {
    if (error?.code === "E_ARTWORK_PNG") {
      throw error;
    }
    throw artworkError("E_ARTWORK_PNG", "Could not rasterize artwork", error);
  }
}

function artworkError(code, message, cause) {
  return Object.assign(new Error(message, { cause }), { code });
}
