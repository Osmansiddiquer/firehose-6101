(if (not #t) 1 0)  ; => 0
(if (not #f) 1 0)  ; => 1
(if (not (> 2 1)) 1 0)  ; => 0
(if (not (not (> 2 1))) 1 0)  ; => 1
(not)  ; => SchemeEvaluationError
(not #f #f)  ; => SchemeEvaluationError
(define (not a b) (- a b))  ; => something
(not 9 2)  ; => 7
