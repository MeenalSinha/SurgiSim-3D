# Contributing to SurgiSim-3D

First off, thank you for considering contributing to SurgiSim-3D! It's people like you that make high-stakes AI safer and more transparent.

## 🌈 Our Mission
We aim to build the most reliable, explainable, and safe multi-agent system for surgical decision support.

## 🚩 How Can I Contribute?

### Reporting Bugs
- Use the **GitHub Issue Tracker**.
- Describe the exact steps to reproduce the issue.
- Include your environment details (OS, Browser, Python version).

### Suggesting Enhancements
- Open an issue with the tag `enhancement`.
- Describe the "why" — how does this improve surgical safety or system performance?

### Pull Requests
1.  Fork the repo and create your branch from `main`.
2.  If you've added code that should be tested, add tests!
3.  Ensure the test suite passes (`pytest` and `npm test`).
4.  Update documentation if you change an API or agent interface.
5.  All commits should follow [Conventional Commits](https://www.conventionalcommits.org/).

## 🛠️ Development Workflow

1.  **Backend**: Follow the [Setup Guide](docs/SETUP.md). We use `black` for formatting and `flake8` for linting.
2.  **Frontend**: We use `React 18` and `Tailwind CSS`. Ensure components are accessible and responsive.
3.  **Agents**: If adding a new agent, ensure it inherits from a base interface (if applicable) and includes structured logging using `get_logger`.

## 🎨 Style Guidelines

- **Python**: PEP 8.
- **Javascript**: Airbnb Style Guide (with React modifications).
- **Markdown**: Consistent heading hierarchy and clean code blocks.

## ⚖️ Code of Conduct
Please be respectful and professional. We follow the [Contributor Covenant](https://www.contributor-covenant.org/).

## 📞 Questions?
Reach out to the lead maintainers or open a discussion on the GitHub repository.
