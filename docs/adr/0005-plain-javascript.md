# 0005: Plain JavaScript, and only text on the page

**Situation.** Every value on the page was written by a stranger. One forgotten escape would let a webhook
run code in the browser of the person who reads it.

**Decision.** No framework and no templates. Values reach the page only through `textContent`, and the browser is
told to run nothing but the files of this server.

**Why.** Two independent walls. A [test](../../tests/test_page.py) looks for forbidden functions such as `innerHTML`.

**Alternatives.** React or Vue: they escape too, but bring a build step and many packages for one page.

**Price.** The list is drawn again after every change. With 500 requests that is fine, with 50,000 it would not be.
