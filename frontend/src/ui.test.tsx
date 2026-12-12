import { render, screen } from "@testing-library/react";
import { qs } from "./api";
import { Badge, V } from "./components/ui";

// Source strings are English; these tests pin English, the pt tests set Portuguese.
beforeEach(() => localStorage.setItem("lang", "en"));

describe("V (value display)", () => {
  it("renders missing values as a dash, never as 0", () => {
    render(<div data-testid="x"><V v={null} /><V v={undefined} /></div>);
    expect(screen.getByTestId("x").textContent).toBe("——");
  });
  it("keeps zero as zero", () => {
    render(<div data-testid="z"><V v={0} /></div>);
    expect(screen.getByTestId("z").textContent).toBe("0");
  });
  it("renders ranges and position objects", () => {
    render(<div data-testid="r"><V v={{ min: 1, max: 3 }} /> <V v={{ raw: "p" }} /></div>);
    expect(screen.getByTestId("r").textContent).toBe("1–3 p");
  });
});

describe("V with large numbers", () => {
  it("groups thousands in exact values and ranges", () => {
    render(<div data-testid="g"><V v={{ min: 950000, max: 10000000 }} /> <V v={9750} /></div>);
    expect(screen.getByTestId("g").textContent).toBe("950,000–10,000,000 9750");
  });
});

describe("qs", () => {
  it("drops empty params and repeats arrays", () => {
    expect(qs({ a: "", b: null, c: 1, d: ["x", "y"] })).toBe("?c=1&d=x&d=y");
  });
});

it("Badge shows the level", () => {
  render(<Badge level="low" />);
  expect(screen.getByText("low")).toBeInTheDocument();
});

describe("Portuguese (default language)", () => {
  beforeEach(() => localStorage.removeItem("lang"));
  it("formats numbers with pt-BR grouping", () => {
    render(<div data-testid="p"><V v={{ min: 950000, max: 10000000 }} /> <V v={9750} /></div>);
    expect(screen.getByTestId("p").textContent).toBe("950.000–10.000.000 9750");
  });
  it("translates the Badge level", () => {
    render(<Badge level="low" />);
    expect(screen.getByText("baixa")).toBeInTheDocument();
  });
});
