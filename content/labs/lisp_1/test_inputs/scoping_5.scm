(define (curve a) (lambda (n) (+ (* a n n) 1)))  ; => something
(define (choose n a) (curve n))  ; => something
((choose 2 100) 3)  ; => 19
(define n 7)  ; => 7
(define a (choose 4 n))  ; => something
(a 10)  ; => 401
n  ; => 7
