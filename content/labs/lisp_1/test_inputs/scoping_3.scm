(define (distance hours) (* hours speed))  ; => something
(define speed 80)  ; => 80
(distance 2)  ; => 160
((lambda (speed) (distance 2)) 5)  ; => 160
speed  ; => 80
hours  ; => SchemeNameError
