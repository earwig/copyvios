function update_screen_size() {
    var cache = cache_cookie();
    var data = {
        "width": window.screen.availWidth,
        "height": window.screen.availHeight
    }
    if (!cache || cache["width"] != data["width"] || cache["height"] != data["height"]) {
        set_cookie("CopyviosScreenCache", JSON.stringify(data), 365 * 3);
    }
}

function cache_cookie() {
    var cookie = get_cookie("CopyviosScreenCache");
    if (cookie) {
        try {
            data = JSON.parse(cookie);
            var width = data.width;
            var height = data.height;
            if (width && height) {
                return {"width": width, "height": height};
            }
        }
        catch (SyntaxError) {}
    }
    return false;
}

// Cookie code partially based on http://www.quirksmode.org/js/cookies.html

function get_cookie(name) {
    var nameEQ = name + "=";
    var ca = document.cookie.split(";");
    for (var i = 0; i < ca.length; i++) {
        var c = ca[i];
        while (c.charAt(0) == " ") {
            c = c.substring(1, c.length);
        }
        if (c.indexOf(nameEQ) == 0) {
            var value = window.atob(c.substring(nameEQ.length, c.length));
            if (value.indexOf("--cpv2") == 0) {
                return value.substring("--cpv2".length, value.length);
            }
        }
    }
    return null;
}

function set_cookie_with_date(name, value, date) {
    value = window.btoa("--cpv2" + value);
    if (date) {
        var expires = "; expires=" + date.toUTCString();
    }
    else {
        var expires = "";
    }
    document.cookie = name + "=" + value + expires + "; path=" + document.body.dataset.path;
}

function set_cookie(name, value, days) {
    if (days) {
        var date = new Date();
        date.setTime(date.getTime() + (days * 24 * 60 * 60 * 1000));
        set_cookie_with_date(name, value, date);
    }
    else {
        set_cookie_with_date(name, value, null);
    }
}

function toggle_notice() {
    var details = $("#notice-collapse-box"),
        trigger = $("#notice-collapse-trigger");
    if (details.is(":hidden")) {
        details.show();
        trigger.text("[hide]");
    }
    else {
        details.hide();
        trigger.text("[show]");
    }
}

function install_notice() {
    var details = $("#notice-collapse-box"),
        trigger = $("#notice-collapse-trigger");
    if (details.length >= 0 && trigger.length >= 0) {
        trigger.replaceWith($("<a/>", {
            id: "notice-collapse-trigger",
            href: "#",
            text: "[show]",
            click: function() {
                toggle_notice();
                return false;
            }
        }));
        details.hide();
    }
}

$(document).ready(function() {
    $("#language-selector a").removeAttr("href");
    var $language = $("#language-selector select").prop("hidden", false);
    if (new URL(window.location.href).searchParams.has("uselang")) {
        // Allow reselecting the saved preference to clear a temporary override.
        $language.prop("selectedIndex", -1);
    }
    $language.change(function() {
        var days = this.value ? 365 * 3 : -1;
        set_cookie("CopyviosInterfaceLanguage", this.value, days);
        var url = new URL(window.location.href);
        url.searchParams.delete("uselang");
        url.hash = "";
        window.location.replace(url.href);
    });

    $("#action-search").change(function() {
        $(".cv-search").prop("disabled", false);
        $(".cv-compare").prop("disabled", true);
        $(".cv-search-oo-ui").addClass("oo-ui-widget-enabled").removeClass("oo-ui-widget-disabled");
        $(".cv-compare-oo-ui").addClass("oo-ui-widget-disabled").removeClass("oo-ui-widget-enabled");
    });
    $("#action-compare").change(function() {
        $(".cv-search").prop("disabled", true);
        $(".cv-compare").prop("disabled", false);
        $(".cv-search-oo-ui").addClass("oo-ui-widget-disabled").removeClass("oo-ui-widget-enabled");
        $(".cv-compare-oo-ui").addClass("oo-ui-widget-enabled").removeClass("oo-ui-widget-disabled");
    });

    if ($("#action-search" ).is(":checked")) $("#action-search" ).change();
    if ($("#action-compare").is(":checked")) $("#action-compare").change();

    $("#cv-form").submit(function() {
        if ($("#action-search").is(":checked")) {
            var hidden = [
                ["engine", "use_engine"], ["links", "use_links"],
                ["turnitin", "turnitin"]];
            $.each(hidden, function(i, val) {
                if ($("#cv-cb-" + val[0]).is(":checked"))
                    $("#cv-form input[type='hidden'][name='" + val[1] + "']")
                        .prop("disabled", true);
            });
        }
        $("#cv-form button[type='submit']")
            .prop("disabled", true)
            .css("cursor", "progress")
            .parent()
            .addClass("oo-ui-widget-disabled")
            .removeClass("oo-ui-widget-enabled");
    });

    if ($("#cv-additional").length >= 0) {
        $("#cv-additional").css("display", "block");
        $(".source-default-hidden").css("display", "none");
        $("#show-additional-sources").click(function() {
            $(".source-default-hidden").css("display", "");
            $("#cv-additional").css("display", "none");
            return false;
        });
    }

    if ($(".login-link").length >= 0) {
        $(".login-link").click(function(e) {
            e.preventDefault();
            var $loginForm = $("<form>")
                .attr("action", "/login")
                .attr("method", "POST");

            // Tell `/login` where to go after logging in
            $loginForm.append(
                $("<input>")
                    .attr("type", "hidden")
                    .attr("name", "next")
                    .attr("value", window.location.pathname + window.location.search)
            )

            $("body").after($loginForm);
            $loginForm.trigger("submit");
            $loginForm.remove();
            return false;
        });
    }

    if ($(".logout-link").length >= 0) {
        $(".logout-link").click(function(e) {
            e.preventDefault();
            if (!confirm(this.dataset.confirm)) {
                return;
            }

            var $logoutForm = $("<form>")
                .attr("action", "/logout")
                .attr("method", "POST");
            $("body").after($logoutForm);
            $logoutForm.trigger("submit");
            $logoutForm.remove();
            return false;
        });
    }

    install_notice();
});
