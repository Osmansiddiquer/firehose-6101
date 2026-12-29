(define (fourth n) (* n n n n))  ; => something
(define quad fourth)  ; => something
(quad (fourth 2))  ; => 65536
(define (fourth n) 0)  ; => something
(quad 3)  ; => 81
(fourth 3)  ; => 0
