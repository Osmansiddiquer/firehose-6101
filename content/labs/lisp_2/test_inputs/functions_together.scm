(define (double n) (+ n n))  ; => something
(define (times8 n) (double (double (double n))))  ; => something
(times8 6)  ; => 48
(define (area w h) (* w h))  ; => something
(define (box-area w h d) (double (+ (area w h) (area h d) (area w d))))  ; => something
(box-area 2 3 (double 2))  ; => 52
