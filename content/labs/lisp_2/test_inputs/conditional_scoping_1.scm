(define size 6)  ; => 6
(if (> size 5) (define price (* size 2)) (define cost (* size 3)))  ; => 12
price  ; => 12
cost  ; => SchemeNameError
size  ; => 6
