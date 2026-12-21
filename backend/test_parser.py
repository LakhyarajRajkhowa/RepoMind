
from app.intelligence.parsers.cpp_parser import CppParser

source = """
namespace Engine {

class Renderer {
public:
    Renderer();

    void Render(const Camera& camera, float deltaTime);

    bool Initialize(int width, int height);

private:
    int m_width;
};

}
"""

parser = CppParser()

# Parse source code
tree = parser.parse_source(source)  # We'll add this method below.

# Extract symbols using the parser
symbols = parser.extract_symbols(
    tree,
    "test.cpp"
)

for symbol in symbols:
    print(symbol.model_dump())
