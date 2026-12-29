(define a 4)  ; => 4
(let ((b (* a 5)) (c 3)) (+ a b c))  ; => 27
a  ; => 4
b  ; => SchemeNameError
c  ; => SchemeNameError
(let ((b 7)) b)  ; => 7
(let ((b 7)) a)  ; => 4
