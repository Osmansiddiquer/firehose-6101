(if (and (< 2 1) (unknown 5)) 1 0)  ; => 0
(if (and (< 2 1) (< 0 (define count 3))) 1 0)  ; => 0
count  ; => SchemeNameError
(if (and (< 1 2) (< 0 (define count 4))) 1 0)  ; => 1
count  ; => 4
((lambda (n) (if (and (> n 0) (> (/ 12 n) 3)) 1 0)) 0)  ; => 0
