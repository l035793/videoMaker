[简体中文](CONTRIBUTING.md) | English

# Contributing to videoMaker

Thank you for your interest in improving videoMaker! This guide describes the project’s coding conventions, architecture, testing, and contribution practices. Please keep documentation in sync with significant code changes.

## Table of Contents

- [Code Style](#code-style)
- [Architecture](#architecture)
- [Error Handling](#error-handling)
- [Logging](#logging)
- [API Integrations](#api-integrations)
- [Performance and Resource Management](#performance-and-resource-management)
- [Testing](#testing)
- [Commit Messages](#commit-messages)
- [Project-Specific Conventions](#project-specific-conventions)
- [Things to Avoid](#things-to-avoid)
- [Documentation](#documentation)
- [Review Checklist](#review-checklist)
- [References](#references)

## Code Style

### Python

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/).
- Use four spaces for indentation and keep lines within 120 characters.
- Add type hints, especially to public interfaces.
- Give every public function a complete docstring, including its arguments, return value, and possible exceptions.

```python
def generate_image(
    self, prompt: str, output_path: str, max_retries: int = 3
) -> Optional[str]:
    """Generate an image and return its path, or None if generation fails."""
    ...
```

### Naming

| Item | Convention | Examples |
| --- | --- | --- |
| Classes | `PascalCase` | `ImageGenerator`, `MultiAPIImageGenerator` |
| Functions and methods | `snake_case` | `generate_image()`, `check_resume()` |
| Variables | `snake_case` | `output_path`, `max_retries` |
| Constants | `UPPER_SNAKE_CASE` | `MAX_RETRIES`, `CACHE_DIR` |
| Private methods | Leading underscore | `_get_cache_path()` |

## Architecture

Keep the code modular and focused. Each module should have a clear responsibility; service classes should handle a specific service (such as TTS, image generation, or video composition), and utility functions should remain general-purpose.

The project’s main components include:

```text
videoMaker/
├── exceptions.py      # Shared exception definitions
├── constants.py       # Shared constants
├── models/            # Data models
├── services/          # Independent, replaceable services
├── utils/             # Utility functions
└── config.py          # Configuration management
```

- Prefer dependency injection or factory functions when selecting services.
- Put configuration in `config.yaml` and shared constants in `constants.py`; avoid hard-coded settings.
- Keep changes focused and update relevant documentation when behavior or architecture changes.

## Error Handling

Use the project’s custom exceptions rather than generic exceptions for expected application errors. Preserve validation errors when callers need to handle them; log and handle recoverable service errors; wrap unexpected errors in an appropriate project exception.

```python
try:
    result = api.generate_image(prompt, output_path)
except ValidationError:
    raise
except ImageGenerationError as exc:
    logger.error("Image generation failed: %s", exc)
    return None
except Exception as exc:
    logger.exception("Unexpected image generation error")
    raise ImageGenerationError(f"Image generation failed: {exc}") from exc
```

The shared exception hierarchy is rooted at `VideoMakerError` and includes errors such as `ConfigError`, `StoryGenerationError`, `TTSError`, `ImageGenerationError`, `VideoCompositionError`, `SubtitleGenerationError`, `ValidationError`, and `ResumeError`.

## Logging

Use the appropriate level:

| Level | Use |
| --- | --- |
| `INFO` | Normal progress and successful operations |
| `WARNING` | Recoverable errors, such as a failed API before trying a fallback |
| `ERROR` | Serious failures, such as all image providers failing |

Logs should identify the operation, relevant non-sensitive context, and result. **Never log API keys or other secrets.** Emoji may be used where they improve readability, but keep messages useful and consistent.

## API Integrations

When integrating external APIs:

- Set a request timeout (typically 30 seconds).
- Use a bounded retry policy (typically up to three attempts) where appropriate.
- Respect provider rate limits and add delays when needed (the current image-generation convention is 1.5 seconds).
- Catch and log meaningful errors without exposing credentials.
- For image providers, preserve the existing fallback behavior: try available providers in order and use a safe fallback if all providers fail.
- Validate API results; detect provider rate-limit/error images where applicable.

Cache image results using a key derived from the complete prompt. Prompts should contain the story- and scene-specific details needed to avoid reusing unrelated images.

## Performance and Resource Management

- Use parallel processing for independent work where it is safe to do so; the project uses `ThreadPoolExecutor` for image generation.
- Check the cache before repeating expensive work.
- Use context managers for files and other supported resources.
- Close media resources (such as MoviePy clips) promptly, including on error paths.
- Avoid blocking the main thread with long-running work when an asynchronous or worker-based approach is appropriate.

## Testing

Add or update tests for behavior you change. Prefer tests that do not depend on live external services; mock API calls where practical.

```python
def test_generate_image():
    result = generator.generate_image("test", "/tmp/test.jpg")
    assert result is not None
    assert os.path.exists(result)
```

Integration tests should cover important service interactions and fallback behavior. The architecture tests should verify that exceptions, constants, data models, and service modules are usable.

Run the relevant tests before submitting. The default test command is:

```bash
pytest
```

If you change core logic, run the related tests and report any tests you could not run. If the repository has configured lint or type-check tools, use the existing configuration for the affected code; do not introduce new mandatory tooling without discussion.

## Commit Messages

Use this format:

```text
<type>: <subject>

<body>

<footer>
```

Common types:

| Type | Use |
| --- | --- |
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation-only change |
| `style` | Formatting-only change |
| `refactor` | Code restructuring without intended behavior change |
| `perf` | Performance improvement |
| `test` | Tests |
| `chore` | Build or tooling changes |

Examples: `feat: add a fairy-tale story type`, `fix: detect image-provider rate limits`, `docs: update the setup guide`.

For substantial changes, explain the problem and solution in the commit body. Keep commit subjects concise and descriptive.

## Project-Specific Conventions

### Image generation

- Prompt format: `{title}, {keywords}, {scene}, {style}`.
- Current request delay: 1.5 seconds; typical timeout: 30 seconds; typical retry limit: three attempts.
- Cache against the complete prompt.

### Story generation

- Supported story styles include comeback, heartwarming, suspense/reversal, neighborhood conflict, fairy tales, and children’s English.
- Keyword input uses comma-separated values, for example `keyword1,keyword2,keyword3`.
- Fairy-tale keywords may be recognized automatically.

### Video and output files

- Default video size: 1080 × 1920 (portrait); default frame rate: 30 FPS; encoding preset: `faster`.
- Output directories use `YYYYMMDD_HHMMSS_title`.
- Standard output names include `final_video.mp4`, `audio.mp3`, `subtitles.srt`, and `scene_1.jpg`, `scene_2.jpg`, etc.

## Things to Avoid

Do not:

1. Hard-code settings that belong in `config.yaml` or `constants.py`.
2. Use generic exceptions in place of the project’s custom exceptions for application errors.
3. Ignore errors; handle them or log them with useful context.
4. Expose API keys or other secrets in logs, code, or documentation.
5. Perform lengthy blocking work on the main thread when a suitable worker or asynchronous approach is available.

Use global state, recursion, large-file operations, and frequent I/O with care. Consider configuration/parameter passing, depth limits, memory use, caching, and batching.

## Documentation

Update relevant documentation when a change affects user-visible behavior, APIs, configuration, architecture, dependencies, or performance claims. Depending on the change, this may include:

- `README.md`: features, usage examples, configuration, and changelog.
- `config/config.yaml.example`: configuration changes.
- `docs/`: detailed technical or architecture guides.
- Code comments and docstrings.

Keep documentation consistent with the implementation, use clear language, and ensure examples are complete and runnable. For significant README changelog entries, use a `YYYY-MM-DD` heading and group changes under descriptive subheadings.

## Review Checklist

Before submitting a pull request, check that:

- [ ] The code follows the project’s Python style and includes appropriate type hints and docstrings.
- [ ] Custom exceptions and useful logging are used where appropriate.
- [ ] No settings are hard-coded and no secrets are exposed.
- [ ] Relevant tests pass, or unrun tests are explained.
- [ ] Commit messages follow the project convention.
- [ ] Documentation and examples reflect the change.

## References

- [PEP 8 – Style Guide for Python Code](https://www.python.org/dev/peps/pep-0008/)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [Project documentation](docs/)
- [Architecture guide](docs/PHASE1_ARCHITECTURE.md)
