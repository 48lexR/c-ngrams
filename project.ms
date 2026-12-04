.TITLE "N-gram C-code Generation"
.AUTHOR "Micajah Bullard"
.FAMILY P
.PRINTSTYLE TYPESET

.START

.HEADING 1 "Overview"

.PP
Computer code is notoriously biased towards certain tokens. Programming languages necessarily have rigid syntax designed so that human-built parsers can optimize and compile code. Given this bias, could an n-gram model effectively model, predict, or generate computer code? And what value for n would be the best for that? I hypothesize that an n-gram model may be better at generating code than natural language.

.HEADING 1 "Details"

.PP
I plan on using the Linux kernel as a corpus for this project. The Linux kernel is a massive codebase issued under the GPLv2, so its text is publicly available and usable as long as proper credit is given. To me, C is an obvious choice here. There are no whitesace considerations (unlike Python) and declarations must end with a semicolon (unlike JavaScript.) Moreover, the Linux kernel is massive, harboring around 41 million lines of code.

.PP
One of the major issues will be building a tokenizer. The C programming language is very well-documented, so keywords certainly count as tokens here, but other words (usually called \(lq\)symbols\(rq\) in C/C++) like function or variable names will also need to count. There are also prefixes (like \(lq\)tcp_\(rq\)) and suffixes (like \(lq\)like _H\(rq\)) to take into account. While I could build a byte-pair encoder, I will save that for a last resort.

.PP
Another point of consideration is how to evaluate the output. Two metrics can be used here: the number of compiler errors from clang or gcc, the most popular C compilers; and the loss function, which we discussed in class. Since I'd like to test both prediction and generation, I will probably use both compiler errors and loss functions.

.PP
In generation or prediction, choosing a smoothing algorithm will also matter to the output. In fact, it may be beneficial to test multiple smoothing algorithms.

.HEADING 2 "Plan"

.PP
To reiterate my basic plans, I will use the Linux kernel as a corpus to build an n-gram model. Then, I'll use the resulting n-gram model to test code generation and prediction. I will evaluate the outputs by number of compiler errors and the negative-log loss function. I will test different n\[aq] and different smoothing algorithms as well.
