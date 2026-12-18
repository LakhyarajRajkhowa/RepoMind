
from app.llm.client import LLMClient


def main():
    llm = LLMClient()

    answer = llm.generate_response(
        "Explain what a C++ header file is in two sentences."
    )

    print(answer)


if __name__ == "__main__":
    main()
