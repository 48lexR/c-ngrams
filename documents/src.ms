.TL
Can We Model Programming Languages with N-Gram Models?

.AU
Micajah Bullard

.DA

.AB
Programming languages tend to be heavily biased towards certain tokens in next-token prediction models because of rigid syntax requirements and repetitive programming tasks. Can we therefore use an n-gram model to model programming? This project uses n-gram models from 2 to 30 trained on pieces of the net/ipv4 Linux kernel to evaluate different models and smoothing algorithms. The results show that it is difficult to model programming languages with n-gram models. Future experiments should compare n-gram models to modern transformers.
.AE

.SH
Background

.PP
Programming has always been biased towards certain next tokens. Unlike natural language, programming languages are built to be parsed, interpreted, and sometimes compiled by human-made tools that need to run quickly, so syntax that is easy to understand and easy to parse is a must. As a result, programming syntax is simple, using as few keywords as possible. All programming langauges function in the context of the original Turing Machine, and so they are all abstractions on top of that fundamental concept.

.PP
Because programming languages require such strict syntax, the next word or character is often already determined from context. Consider the for-i loop in C, which almost always has the following form:

.PP
for (int i = 0; i < n; i++ ) {

.PP
The GNU C Compiler (GCC) reads this as fifteen tokens: the for keyword, an open parenthesis, the int keyword, i, = operator, 0, ;, i, < operator, n, ;, i, ++ operator, ), and {. It can easily be inferred that, since it starts with for, it will have some iterator (i) and count up (++) until it reaches a certain value (n,) at which point the loop will exit. This exact line, sparing variable names, is probably in every code base written in C because it is the fastest way to iterate over n items. Another example could be the program entrypoint for GCC, which is written everywhere almost exactly like this:

.PP
int main(int argc, char** argv) {

.PP
The "main" function, as most C programmers know it, is a required entrypoint for any new C executable, so it, too, is in nearly every C code base in the world. Since these one-liners are so common, a n-gram model may be able to pick up on them when evaluating or generating code, especially at higher values of n.

.PP
This project investigates the following specific questions: can n-gram models effectively model and generate C code; and what effects do window size (n-value), smoothing algorithms, and different tokenizers have on overall effectiveness?

.SH
Data and Methodology

.PP
The C programming language was chosen for this project because of its availablility and documentation. C files are tokenized both character-by-character and by symbol (i.e. keywords and variable names). This project uses the CLexer Python library to parse C code as GCC would.

.PP
Potential drawbacks of choosing C as the language of choice include how C handles strings and how it handles symbols. In C, strings are stored as raw bytes (ASCII) in the data section of the program, and later decay into a pointer to the base of the byte array, so strings are parsed as single, unbreakable tokens, regardless of length. Also, in C, symbols like variable names aren't preserved when being parsed because variable names are not allowed in assembly or machine code.

.PP
Since the size of a single C file is arbitrary, gross natural-log loss (NLL) is not enough to evaluate the model alone. This project uses gross NLL per testing file, average NLL per window, gross perplexity per file, and average perplexity per window to evaluate n-gram models. A model is said to be "better" than another if both its perplexity and NLL are less.

.PP
The n-gram models are constructed and tested using tcp files from the net/ipv4 directory in the Linux kernel. Models are built and tested with a 90-10 testing-training split. The resulting windows (grams) and their probabilities are stored in a SQlite database.

.PP
The smoothing algorithms for this project were Laplace (add-1) smoothing, add-k smoothing (for differing k-values), and stupid-backoff. It is expected that stupid-backoff will perform better than the other smoothing algorithms.

.PP
Models are also tested on code generation. Code generation is limited to 4,000 tokens at a maximum. Because the C compiler does not preserve variable names, sample names (like, i, j, k, t, and buf) are inserted where a symbol would otherwise be expected at random. In practice, the C compiler creates an abstract syntax tree, then use the syntax tree to generate assembly code. Finally, it optimizes the assembly code and hands it off to the linker to finish the compilation process. N-gram models are not aware of any abstract syntax, and so are unaware of which symbols are the same, and which are different.

.SH
Results

.SH
Discussion

.SH
Conclusion
