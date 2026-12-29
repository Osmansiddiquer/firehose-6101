(define rate 3)  ; => 3
(let ((times (lambda (n) (* n rate))) (rate 50)) (times 2))  ; => 6
(times 2)  ; => SchemeNameError
(let ((x (+ x 1))) x)  ; => SchemeNameError
(define (make rate) (let ((double (* 2 rate))) (lambda (n) (+ n double))))  ; => something
((make 10) 1)  ; => 21
double  ; => SchemeNameError
