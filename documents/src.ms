.TL
Can We Model Programming Languages with N-Gram Models?

.AU
Micajah Bullard

.DA


.AB
Programming languages tend to be heavily biased towards certain tokens in next-token prediction models because of rigid syntax requirements and repetitive programming tasks. Can we therefore use an n-gram model to model programming? This project uses n-gram models from n=2 to n=30 trained on pieces of the net/ipv4 directory of the Linux kernel to evaluate different models and smoothing algorithms. The results show that it is difficult to model programming languages with n-gram models. Future experiments should compare n-gram models to modern transformers.
.AE

.2C
.NH
Background

.PP
Programming has always been biased towards certain next tokens (Romaniuk, 2020). Unlike natural language, programming languages are built to be parsed, interpreted, and sometimes compiled by human-made tools that need to run quickly, so syntax that is easy to understand and easy to parse is a must. As a result, programming syntax is simple, using as few keywords as possible.

.PP
Because programming languages require such strict syntax, the next word or character is often already determined from context. Consider the for-i loop in C, which almost always has the following form:

.DS L
.ft CR
for (int i = 0; i < n; i++) {
.ft
.DE

.PP
The GNU Compiler Collection (GCC) reads this as fifteen tokens: the for keyword, an open parenthesis, the int keyword, i, = operator, 0, ;, i, < operator, n, ;, i, ++ operator, ), and {. It can easily be inferred that, since it starts with for, it will have some iterator (i) and count up (++) until it reaches a certain value (n), at which point the loop will exit. This exact line, sparing variable names, is probably in every code base written in C because it is the fastest way to iterate over n items. Another example could be the program entry point for GCC, which is written everywhere almost exactly like this:

.DS L
.ft CR
int main(int argc, char** argv) {
.ft
.DE

.PP
The "main" function, as most C programmers know it, is a required entry point for any new C executable, so it, too, is in nearly every C code base in the world. Since these one-liners are so common, an n-gram model may be able to pick up on them when evaluating or generating code, especially at higher values of n.

.PP
This project investigates the following specific questions: can n-gram models effectively model C code; and what effects do window size (n-value), smoothing algorithms, and different tokenizers have on overall effectiveness? Previous works have shown that n-gram models can effectively provide code completion when working in integrated development environments (IDEs; Romaniuk, 2020; Santos et al., 2017). This project expands on those works to ask whether or not n-gram models can fully model programming languages.

.NH
Data and Methodology

.PP
The C programming language was chosen for this project because of its availability and documentation. C files are tokenized both character-by-character and by C token (i.e., keywords, operators, literals, and identifiers). This project uses the CLexer from the Pygments Python library to parse C code.

.PP
Potential drawbacks of choosing C as the language of choice include how C handles strings and how it handles symbols. In C, strings are stored as raw bytes (ASCII) in the data section of the program, and later decay into a pointer to the base of the byte array, so strings are parsed as single, unbreakable tokens, regardless of length. Also, the C tokenizer replaces every identifier (variable, function, and macro names) with a single placeholder token, \f(CR<ID>\fP, so specific names are not preserved. Names differ from one file to the next, so keeping them would make the vocabulary much larger and most of their n-grams would never be seen again; the trade-off is that the models cannot learn which names are used.

.PP
The n-gram models are constructed and tested using tcp files from the net/ipv4 directory in the Linux kernel. Models are built from 34 tcp files and tested on tcp_ao.c. The resulting windows (grams) and their probabilities are stored in an SQLite database.

.PP
The smoothing algorithms for this project were Laplace (add-1) smoothing, add-k smoothing (for k=0.5), and stupid backoff. It is expected that stupid backoff will perform better than the other smoothing algorithms. A model is said to be "better" than another when its average NLL and average perplexity are both less.

.PP
Originally, this project was going to test code generation as well. Support for code generation with these n-gram models will be retained in this code base, but code generation is not evaluated in this project. I decided not to test code generation because I couldn't think of any good ways to quantitatively evaluate code generation. One method I explored was having the n-gram models evaluate their own code generation, but I quickly threw this idea out because they would have artificially low loss and perplexity scores. The code generated by the models would be the same code reflected in the training set, effectively poisoning the results.

.PP
Another method I explored was trying to compile the generated code against the Linux kernel. However, because the tokenizer never actually sees any variable names, variable names are randomly assigned according to a list of common variable names during code generation. I.e., when a model generates a variable name symbol, the generator will randomly assign it an actual variable name (e.g., tmp, buf, i, j, n, m). The result is that code generated by a model shouldn't be able to be compiled due to naming conflicts.

.PP
The complete code base for this project is provided at the following link: https://github.com/48lexR/c-ngrams. The most recent version of this code base is issued under the GPLv2 in order to comply with the Linux kernel and to ensure future accessibility.

.NH
Results

.PP
Figures 1 through 5 show the results for n=2 to n=30, with one line for the C tokenizer and one for the character tokenizer. Each point on a line is one n-gram model tested on the testing data. Both measures are averaged over windows. Each line's lowest value is marked with a dot and given in the legend. Figure 6 shows the percent of n-grams in the testing data that never occurred in the training data, which does not depend on the smoothing algorithm.

.de FIG
.KS
.PDFPIC -C figures/\\$1.pdf 3.0i
.ce
\\s-1\\fBFigure \\$2.\\fP \\$3\\s+1
.sp 0.5
.KE
..
.FIG nll-laplace 1 "Average NLL, Laplace smoothing."
.FIG nll-addk 2 "Average NLL, add-k smoothing (k=0.5)."
.FIG nll-backoff 3 "Average NLL, stupid backoff (\[*a]=0.4)."
.FIG ppl-laplace 4 "Average perplexity, Laplace smoothing."
.FIG ppl-addk 5 "Average perplexity, add-k smoothing (k=0.5)."
.FIG unseen 6 "Unseen n-grams in the testing data."

.PP
Figures 1-5 show a dip in average NLL and perplexity, then an increase across all models. Figure 3 shows that the stupid backoff model's average NLL is much less than the add-1 and add-k models' for small n. Average perplexity for stupid backoff is not pictured because it is not a true measure of perplexity.

.PP
Figure 6 shows that for small values of n, the C tokenizer has a smaller proportion of unseen n-grams, whereas for n > 12, the character-based tokenizer has fewer.

.NH
Discussion

.NH 2
Can n-gram models effectively model C code?

.PP
No. N-gram models are "dumb." They are agnostic to syntactic rules that govern the C programming language, and instead only focus on the most likely token to come next given the previous n-1 tokens. Because of this, they make poor models of large chunks of computer code. This is incredibly similar to how they model natural language, which has similar syntactic rules and structures.

.NH 2
The effects of window size, smoothing algorithms, and different tokenizers

.PP
Across all models, as n increases, average NLL and perplexity decrease, then increase. The initial decrease is probably because smaller n values don't have enough context to accurately predict the next token. So in this case, increasing the window size actually makes the models more accurate. The subsequent increase occurs because past a certain point, most of the windows have never been seen.

.PP
The stupid backoff model has the lowest minimum average NLL. Its perplexity cannot be compared to add-1 and add-k smoothers because of the properties of the backoff: as the model backs off, it penalizes the loss by multiplying by 0.4, which adds to the loss and increases the perplexity exponentially.

.NH 2
Follow-up Experiments

.PP
This project only uses two tokenizers: a character-by-character tokenizer and a C-language specific tokenizer. Tokenization with byte-pair encoding could help produce more effective n-gram models by preserving symbols like variable names without sacrificing the small scope of single characters. Future experiments could show the effects this has on n-gram model predictions.

.PP
This project only uses a small, highly specialized piece of the Linux kernel. Allowing more training data from a broader range of code could help decrease the average NLL across models. This project only uses the C programming language, but programming languages with fewer symbols may be more effectively modeled by n-gram models.

.PP
This project only tested one value for k in add-k smoothing, and only one value of alpha for stupid backoff. Future experiments could test either of these values independently.

.PP
Transformers remain the dominant architecture of code generation because of their ability to reference previous code and to understand abstract syntax of programming languages. Exactly how much better is unknown. Future experiments comparing transformers and n-gram models could better quantify the exact strengths transformers have over n-gram models.

.NH
Conclusion

.PP
Previous research has suggested that small pieces of computer code can be modeled with n-gram models. This project tested various n-gram models to determine how effective n-gram models are at modeling the C programming language. The window size, smoothing algorithms, and different tokenizers were tested. The results show that n-gram models struggle to effectively model programming languages. Future research is needed to determine the difference in effectiveness between transformers and n-gram models.

.SH
References

.\" Left-aligned, so long DOIs don't stretch the line
.na
.XP
Romaniuk, M. (2020). N-gram models for code completion in Pharo. In
.I "Conference Companion of the 4th International Conference on Art, Science, and Engineering of Programming"
(pp. 227\(en228). ACM. https://doi.org/10.1145/3397537.3398483
.XP
Santos, A. L., Prendi, G., Sousa, H., & Ribeiro, R. (2017). Stepwise API usage assistance using n-gram language models.
.I "Journal of Systems and Software" ,
.I 131 ,
461\(en474. https://doi.org/10.1016/j.jss.2016.06.063
