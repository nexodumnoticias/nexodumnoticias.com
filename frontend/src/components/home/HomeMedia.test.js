import React, { act } from "react";
import { createRoot } from "react-dom/client";
import HomeMedia from "./HomeMedia";

jest.mock("@/lib/api", () => ({ API: "/api" }));

let container, root;
const render = (item) => act(() => {
  root.render(<HomeMedia item={item} frame="preview"><span>Play</span></HomeMedia>);
});
const image = () => container.querySelector("img");
const fail = () => act(() => { image().dispatchEvent(new Event("error")); });

beforeEach(() => {
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement("div");
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  delete globalThis.IS_REACT_ACT_ENVIRONMENT;
});

test("sin foto ni miniatura elimina el marco, el logo y la superposición", () => {
  render({ image: " ", video_file: { url: "/api/tv/media/a.mp4" } });
  expect(container.childElementCount).toBe(0);
});

test("prioriza la foto propia y recupera la miniatura de YouTube si falla", () => {
  render({ image: "/api/portada.jpg", image_alt: "La plaza", video: "https://youtu.be/abcdefghijk" });
  expect(image().getAttribute("src")).toBe("/api/portada.jpg");
  expect(image().alt).toBe("La plaza");
  fail();
  expect(decodeURIComponent(image().src)).toContain("i.ytimg.com/vi/abcdefghijk/hqdefault.jpg");
  expect(image().alt).toBe("");
});

test("prueba el original después del optimizador y luego la galería", () => {
  render({ image: "https://example.org/foto.jpg", gallery: [null, { url: "/api/otra.jpg" }] });
  expect(image().src).toContain("/api/img?");
  fail();
  expect(image().src).toBe("https://example.org/foto.jpg");
  fail();
  expect(image().getAttribute("src")).toBe("/api/otra.jpg");
  fail();
  expect(container.childElementCount).toBe(0);
});

test("al cambiar la emisión vuelve a intentar con la imagen nueva", () => {
  render({ source_type: "file", thumbnail: "/api/rota.jpg" });
  fail();
  expect(container.childElementCount).toBe(0);
  render({ source_type: "youtube", url: "https://www.youtube.com/shorts/abcdefghijk" });
  expect(decodeURIComponent(image().src)).toContain("/vi/abcdefghijk/hqdefault.jpg");
  expect(container.querySelector("span")).not.toBeNull();
});
