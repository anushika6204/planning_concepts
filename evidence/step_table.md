| Step | Needs (preconditions) | Gives (effects) |
|---|---|---|
| write_code | requirements | code |
| run_tests | code | tests_pass |
| build_image | code | image |
| deploy | tests_pass, image | live |
| smoke_test | live | verified |
