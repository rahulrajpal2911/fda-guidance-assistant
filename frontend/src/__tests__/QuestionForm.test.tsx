import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { QuestionForm } from "../components/QuestionForm";

describe("QuestionForm", () => {
  it("renders a textarea and submit button", () => {
    render(<QuestionForm onSubmit={vi.fn()} />);
    expect(screen.getByRole("textbox")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /ask/i })).toBeInTheDocument();
  });

  it("submit button disabled when empty", () => {
    render(<QuestionForm onSubmit={vi.fn()} />);
    expect(screen.getByRole("button", { name: /ask/i })).toBeDisabled();
  });

  it("submit button enabled after typing", async () => {
    const user = userEvent.setup();
    render(<QuestionForm onSubmit={vi.fn()} />);
    await user.type(screen.getByRole("textbox"), "What is CGMP?");
    expect(screen.getByRole("button", { name: /ask/i })).not.toBeDisabled();
  });

  it("calls onSubmit with trimmed value", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<QuestionForm onSubmit={onSubmit} />);
    await user.type(screen.getByRole("textbox"), "  What is data integrity?  ");
    await user.click(screen.getByRole("button", { name: /ask/i }));
    expect(onSubmit).toHaveBeenCalledWith("What is data integrity?");
  });

  it("disabled prop disables textarea and button", () => {
    render(<QuestionForm onSubmit={vi.fn()} disabled />);
    expect(screen.getByRole("textbox")).toBeDisabled();
    expect(screen.getByRole("button", { name: /ask/i })).toBeDisabled();
  });

  it("shows character count", async () => {
    const user = userEvent.setup();
    render(<QuestionForm onSubmit={vi.fn()} />);
    await user.type(screen.getByRole("textbox"), "Hello");
    expect(screen.getByText(/995 characters remaining/i)).toBeInTheDocument();
  });

  it("does not submit when disabled", () => {
    const onSubmit = vi.fn();
    render(<QuestionForm onSubmit={onSubmit} disabled />);
    // Can't type (disabled), force via fireEvent for coverage
    fireEvent.submit(screen.getByRole("form", { name: /ask/i }));
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("does not submit empty after whitespace-only input", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<QuestionForm onSubmit={onSubmit} />);
    await user.type(screen.getByRole("textbox"), "   ");
    fireEvent.submit(screen.getByRole("form", { name: /ask/i }));
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
