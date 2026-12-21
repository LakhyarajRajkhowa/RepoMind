from app.intelligence.parsers.cpp_parser import CppParser


SOURCE = """
namespace Engine {

class Renderer {
public:
    Renderer();
    void Render(const Camera& camera, float deltaTime);

protected:
    float m_opacity;

private:
    int m_width;
};

struct Vertex {
    float x;
    float y;
};

}
"""


def main():
    parser = CppParser()
    syntax_tree = parser.parse_source(SOURCE)
    symbols = parser.extract_symbols(syntax_tree, "test.cpp")

    for symbol in symbols:
        print(symbol.model_dump())


if __name__ == "__main__":
    main()
