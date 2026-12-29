(define a 3)  ; => 3
(define (work a) (begin (let ((b (* a 2)) (c 1)) (set! a (+ b c))) (define d a) (+ a d)))  ; => something
(work 10)  ; => 42
a  ; => 3
b  ; => SchemeNameError
d  ; => SchemeNameError
((lambda (n) (begin (del n) n)) 4)  ; => SchemeNameError
((lambda (a) (begin (del a) a)) 4)  ; => 3
