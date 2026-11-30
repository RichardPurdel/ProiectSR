document.addEventListener("DOMContentLoaded", () => {

    const historyList = document.getElementById(
        "history-list"
    );

    const totalSearches = document.getElementById(
        "total-searches"
    );

    const emptyState = document.getElementById(
        "history-empty-state"
    );

    const clearButton = document.getElementById(
        "clear-history-button"
    );

    const historyMessage = document.getElementById(
        "history-message"
    );

    const deleteButtons = document.querySelectorAll(
        ".delete-search-button"
    );

    let loading = false;


    // Update the search counter

    function updateSearchCount() {

        const count = historyList.querySelectorAll(
            ".history-card"
        ).length;

        totalSearches.textContent = count;

        emptyState.hidden = count > 0;

        clearButton.hidden = count === 0;

    }


    // Display status messages

    function showMessage(text, type) {

        historyMessage.textContent = text;

        historyMessage.className =
            `history-message ${type}`;

    }


    // Disable buttons while processing a request

    function setLoading(value) {

        loading = value;

        clearButton.disabled = value;

        deleteButtons.forEach(button => {

            button.disabled = value;

        });

    }


    // Send a DELETE request

    async function sendDeleteRequest(url) {

        const response = await fetch(url, {

            method: "DELETE",

            headers: {
                "Accept": "application/json"
            }

        });

        if (response.redirected) {

            throw new Error(
                "Please log in again."
            );

        }

        const data = await response.json()
            .catch(() => null);

        if (!response.ok || !data || !data.success) {

            throw new Error(
                data?.error ||
                "Unable to update search history."
            );

        }

        return data;

    }


    // Delete an individual search

    deleteButtons.forEach(button => {

        button.addEventListener("click", async () => {

            if (loading) return;

            const url = button.dataset.url;

            const card = button.closest(
                ".history-card"
            );

            setLoading(true);

            showMessage(
                "Removing search...",
                ""
            );

            try {

                const data = await sendDeleteRequest(url);

                card.remove();

                updateSearchCount();

                showMessage(
                    data.message,
                    "success"
                );

            } catch (error) {

                showMessage(
                    error.message,
                    "error"
                );

            } finally {

                setLoading(false);

            }

        });

    });


    // Clear the entire search history

    clearButton.addEventListener("click", async () => {

        if (loading) return;

        const confirmed = window.confirm(

            "Are you sure you want to clear your entire " +
            "search history? This action cannot be undone."

        );

        if (!confirmed) return;

        const url = clearButton.dataset.url;

        setLoading(true);

        showMessage(
            "Clearing search history...",
            ""
        );

        try {

            const data = await sendDeleteRequest(url);

            historyList.replaceChildren();

            updateSearchCount();

            showMessage(
                data.message,
                "success"
            );

        } catch (error) {

            showMessage(
                error.message,
                "error"
            );

        } finally {

            setLoading(false);

        }

    });


    updateSearchCount();

});