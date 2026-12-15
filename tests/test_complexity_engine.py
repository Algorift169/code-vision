from codevision.complexity import ComplexityAnalyzer


def _analyze(source: str):
    return ComplexityAnalyzer().analyze(source, file_path="sample.c", language="c")


def _function(report, name: str):
    return next(item for item in report.functions if item.name == name)


def test_time_complexity_distinguishes_fixed_and_input_bound_loops() -> None:
    report = _analyze("""
int empty(void) { return 0; }
int fixed(void) { for (int i = 0; i < 64; i++) process(i); return 0; }
int input_dependent(int n) { for (int i = 0; i < n; i++) process(i); return 0; }
int decremental(void) { for (int i = 63; i >= 0; i--) process(i); return 0; }
""")

    assert _function(report, "empty").time_complexity == "O(1)"
    assert _function(report, "fixed").time_complexity == "O(1)"
    assert _function(report, "input_dependent").time_complexity == "O(n)"
    assert _function(report, "decremental").time_complexity == "O(1)"


def test_time_complexity_composes_nested_and_sequential_loops() -> None:
    report = _analyze("""
int nested(int n) {
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) process(i, j);
    return 0;
}
int triple(int n) {
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++)
            for (int k = 0; k < n; k++) process(i, j, k);
    return 0;
}
int sequential(int n) {
    for (int i = 0; i < n; i++) process(i);
    for (int j = 0; j < n; j++) process(j);
    return 0;
}
int fixed_outer(int n) {
    for (int i = 0; i < 10; i++)
        for (int j = 0; j < n; j++) process(i, j);
    return 0;
}
""")

    assert _function(report, "nested").time_complexity == "O(n²)"
    assert _function(report, "triple").time_complexity == "O(n³)"
    assert _function(report, "sequential").time_complexity == "O(n)"
    assert _function(report, "fixed_outer").time_complexity == "O(n)"


def test_time_complexity_recognizes_logarithmic_and_fixed_width_loops() -> None:
    report = _analyze("""
int logarithmic(int n) { while (n > 1) n /= 2; return n; }
int fixed_width(uint32_t val) { while (val > 0) val = val / 10; return val; }
int constant_while(void) { int i = 0; while (i < 64) i++; return i; }
int break_while(int n) { while (n > 0) { n--; if (n == 10) break; } return n; }
""")

    assert _function(report, "logarithmic").time_complexity == "O(log n)"
    assert _function(report, "fixed_width").time_complexity == "O(1)"
    assert _function(report, "constant_while").time_complexity == "O(1)"
    assert _function(report, "break_while").time_complexity == "O(n)"
    assert _function(report, "break_while").time_confidence == "medium"


def test_time_complexity_propagates_called_function_complexity() -> None:
    report = _analyze("""
void helper(int n) { for (int i = 0; i < n; i++) process(i); }
void main_function(int n) { for (int i = 0; i < n; i++) helper(n); }
""")

    assert _function(report, "helper").time_complexity == "O(n)"
    assert _function(report, "main_function").time_complexity == "O(n²)"


def test_recursion_is_classified_without_infinite_analysis() -> None:
    report = _analyze("""
int factorial(int n) { if (n <= 1) return 1; return n * factorial(n - 1); }
int fibonacci(int n) { if (n <= 1) return n; return fibonacci(n - 1) + fibonacci(n - 2); }
int binary_search(int n) { if (n <= 1) return n; return binary_search(n / 2); }
void merge_sort(int n) {
    if (n <= 1) return;
    int mid = n / 2;
    merge_sort(mid);
    merge_sort(n - mid);
    for (int i = 0; i < n; i++) process(i);
}
""")

    assert _function(report, "factorial").time_complexity == "O(n)"
    assert _function(report, "fibonacci").time_complexity == "O(2^n)"
    assert _function(report, "binary_search").time_complexity == "O(log n)"
    assert _function(report, "merge_sort").time_complexity == "O(n log n)"


def test_cognitive_complexity_uses_nesting_and_logical_sequences() -> None:
    report = _analyze("""
int single_if(int a) { if (a) return 1; return 0; }
int sequential_if(int a, int b) { if (a) return 1; if (b) return 2; return 0; }
int nested_if(int a, int b, int c) {
    if (a) if (b) if (c) return 1;
    return 0;
}
int else_if(int a, int b) { if (a) return 1; else if (b) return 2; else return 0; }
int logical(int a, int b, int c) { if (a && b && c) process(); return 0; }
int logical_or(int a, int b, int c) { if (a || b || c) process(); return 0; }
int mixed_logical(int a, int b, int c) { if (a && b || c) process(); return 0; }
int early_return(int a, int b) { if (a) return 1; if (b) return 2; return 0; }
int many_declarations(int a) { int x = 1; int y = 2; int z = 3; return a + x + y + z; }
""")

    assert _function(report, "single_if").cognitive == 2
    assert _function(report, "sequential_if").cognitive == 4
    assert _function(report, "nested_if").cognitive == 6
    assert _function(report, "else_if").cognitive == 2
    assert _function(report, "logical").cognitive == 2
    assert _function(report, "logical_or").cognitive == 2
    assert _function(report, "mixed_logical").cognitive == 3
    assert _function(report, "early_return").cognitive == 4
    assert _function(report, "many_declarations").cognitive == 0


def test_cyclomatic_complexity_uses_standard_decision_counting() -> None:
    report = _analyze("""
int straight(void) { return 1; }
int one_decision(int a) { if (a) return 1; return 0; }
int nested(int a, int b) { if (a) if (b) return 1; return 0; }
int switch_case(int a) { switch (a) { case 1: return 1; case 2: return 2; default: return 0; } }
int loop(int n) { for (int i = 0; i < n; i++) process(i); return 0; }
int compound(int a, int b, int c) { if (a && b && c) return 1; return 0; }
int conditional(int a) { return a ? 1 : 0; }
""")

    assert _function(report, "straight").cyclomatic == 1
    assert _function(report, "one_decision").cyclomatic == 2
    assert _function(report, "nested").cyclomatic == 3
    assert _function(report, "switch_case").cyclomatic == 3
    assert _function(report, "loop").cyclomatic == 2
    assert _function(report, "compound").cyclomatic == 4
    assert _function(report, "conditional").cyclomatic == 2


def test_space_complexity_distinguishes_fixed_vla_and_owned_allocation() -> None:
    report = _analyze("""
void fixed(void) { int x = 1; int arr[64]; }
void vla(int n) { int arr[n]; }
void allocated(int n) { int *arr = malloc(n * sizeof(int)); }
void caller_buffer(int *out, int n) { for (int i = 0; i < n; i++) out[i] = i; }
int recursive_stack(int n) { if (n <= 1) return 1; return recursive_stack(n - 1); }
""")

    assert _function(report, "fixed").space_complexity == "O(1)"
    assert _function(report, "vla").space_complexity == "O(n)"
    assert _function(report, "allocated").space_complexity == "O(n)"
    assert _function(report, "caller_buffer").space_complexity == "O(1)"
    assert _function(report, "recursive_stack").space_complexity == "O(n)"
