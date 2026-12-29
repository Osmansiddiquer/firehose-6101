(if (or (< 1 2) (unknown 5)) 1 0)  ; => 1
(if (or (< 1 2) (< 0 (define count 3))) 1 0)  ; => 1
count  ; => SchemeNameError
(if (or (< 2 1) (< 0 (define count 4))) 1 0)  ; => 1
count  ; => 4
((lambda (n) (if (or (equal? n 0) (> (/ 12 n) 3)) 1 0)) 0)  ; => 1
