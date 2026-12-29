(define (paint) (* walls 4))  ; => something
(paint)  ; => SchemeNameError
(define walls 6)  ; => 6
(paint)  ; => 24
(define walls 1)  ; => 1
(paint)  ; => 4
