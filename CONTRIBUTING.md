# Contributing to Saudi Real Estate Analyzer

Thank you for your interest in contributing! This document provides guidelines for contributing to this project.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/yourusername/saudi-real-estate-analyzer.git
   cd saudi-real-estate-analyzer
   ```

3. **Set up development environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -e ".[dev]"
   ```

## Development Workflow

### Branch Strategy

- `main` - Production-ready code
- `develop` - Integration branch for features
- `feature/*` - New features
- `fix/*` - Bug fixes
- `docs/*` - Documentation updates

### Making Changes

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following our coding standards

3. **Write tests** for new functionality

4. **Run the test suite**:
   ```bash
   pytest tests/ -v --cov=src
   ```

5. **Format your code**:
   ```bash
   black src/ tests/
   flake8 src/ tests/
   ```

6. **Commit your changes**:
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

## Coding Standards

### Python Style

- Follow PEP 8
- Use type hints where possible
- Maximum line length: 100 characters
- Use meaningful variable names

### Docstrings

Use Google-style docstrings:

```python
def function_name(param1: str, param2: int) -> bool:
    """
    Brief description of function.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When something goes wrong
    """
    pass
```

### Commit Messages

Follow conventional commits format:

- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `test:` - Test additions or changes
- `refactor:` - Code refactoring
- `perf:` - Performance improvements
- `chore:` - Maintenance tasks

Example:
```
feat: add neighborhood comparison feature

- Implement compare_neighborhoods method
- Add visualization for comparison results
- Update documentation
```

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_analyzer.py -v

# Run specific test
pytest tests/test_analyzer.py::TestPriceAnalyzer::test_analyze_trends -v
```

### Writing Tests

- Place tests in `tests/` directory
- Name test files `test_*.py`
- Name test functions `test_*`
- Use fixtures for common setup
- Aim for >80% code coverage

Example:

```python
def test_feature_name():
    """Test description."""
    # Arrange
    data = setup_test_data()
    
    # Act
    result = function_under_test(data)
    
    # Assert
    assert result == expected_value
```

## Pull Request Process

1. **Update documentation** for any new features

2. **Ensure all tests pass**:
   ```bash
   pytest tests/ --cov=src
   ```

3. **Update CHANGELOG.md** with your changes

4. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

5. **Create a Pull Request** on GitHub with:
   - Clear title and description
   - Link to related issues
   - Screenshots (if UI changes)
   - Test results

6. **Address review feedback** promptly

## Code Review Guidelines

### For Contributors

- Be responsive to feedback
- Keep PRs focused and small
- Explain your reasoning
- Update PR based on feedback

### For Reviewers

- Be constructive and kind
- Explain the "why" behind suggestions
- Approve when changes meet standards
- Use GitHub's review features

## Adding New Features

When adding significant features:

1. **Open an issue** first to discuss the approach
2. **Write design document** for complex features
3. **Update documentation** including:
   - README.md
   - API documentation
   - Usage examples
4. **Add integration tests**

## Performance Considerations

- Use generators for large data streams
- Implement proper caching strategies
- Profile code for bottlenecks
- Consider memory usage
- Test with realistic data volumes

## Questions?

- Open an issue for bugs or feature requests
- Start a discussion for questions
- Check existing issues before creating new ones

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Saudi Real Estate Analyzer!
