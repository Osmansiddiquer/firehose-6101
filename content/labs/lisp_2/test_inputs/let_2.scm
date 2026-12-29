(define a 4)  ; => 4
(define b 1)  ; => 1
(let ((a (+ a 1)) (b (* a 10))) (- b a))  ; => 35
a  ; => 4
b  ; => 1
(let ((a 2)) (let ((b (+ a a)) (a 3)) (* a b)))  ; => 12
a  ; => 4
